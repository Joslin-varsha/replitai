<?php
/**
 * Product Sync Manager
 * Syncs products from Meta API to MySQL database
 * 
 * Usage:
 * $sync = new ProductSync($db, $meta_api);
 * $sync->syncAllProducts();
 */

class ProductSync {
    private $db;
    private $meta_api;
    private $sync_log_id;
    
    public function __construct($db, $meta_api) {
        $this->db = $db;
        $this->meta_api = $meta_api;
    }
    
    /**
     * Sync all products from Meta catalog
     */
    public function syncAllProducts() {
        $this->startSyncLog('full_sync');
        
        try {
            // Get catalog details
            $catalog = $this->meta_api->getCatalogDetails();
            if (!$catalog['success']) {
                $this->logError('Failed to fetch catalog details');
                return false;
            }
            
            // Upsert catalog
            $this->upsertCatalog($catalog['data']);
            
            // Get all products
            $products_synced = 0;
            $products_updated = 0;
            $after = null;
            
            do {
                $result = $this->meta_api->getCatalogProducts(100, $after);
                
                if (!$result['success']) {
                    break;
                }
                
                $products = $result['data']['data'] ?? [];
                
                foreach ($products as $product) {
                    $sync_result = $this->syncProduct($product);
                    
                    if ($sync_result['is_new']) {
                        $products_synced++;
                    } else {
                        $products_updated++;
                    }
                }
                
                $after = $result['data']['paging']['cursors']['after'] ?? null;
                
            } while ($after);
            
            $this->completeSyncLog((int)$products_synced, (int)$products_updated, 0);
            return true;
            
        } catch (Exception $e) {
            $this->logError($e->getMessage());
            return false;
        }
    }
    
    /**
     * Sync individual product
     */
    private function syncProduct($product_data) {
        try {
            $meta_product_id = $product_data['id'];
            $catalog_id = $product_data['catalog_id'] ?? '';
            
            // Check if product exists
            $existing = $this->db->queryOne(
                "SELECT id FROM meta_products WHERE meta_product_id = ?",
                [$meta_product_id]
            );
            
            $product_data_insert = [
                'meta_product_id' => $meta_product_id,
                'catalog_id' => $catalog_id,
                'name' => $product_data['name'] ?? 'Unnamed Product',
                'description' => $product_data['description'] ?? '',
                'price' => $product_data['price'] ?? 0,
                'currency' => $product_data['currency'] ?? 'USD',
                'image_url' => $product_data['image_url'] ?? '',
                'status' => $product_data['status'] ?? 'active',
                'last_synced_at' => date('Y-m-d H:i:s')
            ];
            
            if ($existing) {
                // Update existing product
                $result = $this->db->update('meta_products', $product_data_insert, 
                    ['meta_product_id' => $meta_product_id]);
                return ['success' => true, 'is_new' => false];
            } else {
                // Insert new product
                $result = $this->db->insert('meta_products', $product_data_insert);
                if ($result['success']) {
                    $product_id = $result['id'];
                    
                    // Store in search cache
                    $this->updateSearchCache($product_id, $product_data);
                    
                    return ['success' => true, 'is_new' => true];
                }
            }
            
            return ['success' => false, 'error' => 'Insert failed'];
            
        } catch (Exception $e) {
            return ['success' => false, 'error' => $e->getMessage()];
        }
    }
    
    /**
     * Upsert catalog information
     */
    private function upsertCatalog($catalog_data) {
        try {
            $meta_catalog_id = $catalog_data['id'];
            
            $existing = $this->db->queryOne(
                "SELECT id FROM meta_catalogs WHERE meta_catalog_id = ?",
                [$meta_catalog_id]
            );
            
            $catalog_insert = [
                'meta_catalog_id' => $meta_catalog_id,
                'name' => $catalog_data['name'] ?? 'Unnamed Catalog',
                'description' => $catalog_data['description'] ?? '',
                'last_synced_at' => date('Y-m-d H:i:s')
            ];
            
            if ($existing) {
                $this->db->update('meta_catalogs', $catalog_insert, 
                    ['meta_catalog_id' => $meta_catalog_id]);
            } else {
                $this->db->insert('meta_catalogs', $catalog_insert);
            }
            
        } catch (Exception $e) {
            return false;
        }
    }
    
    /**
     * Update search cache for AI search
     */
    private function updateSearchCache($product_id, $product_data) {
        try {
            // Generate searchable text
            $search_text = $product_data['name'] . ' ' . ($product_data['description'] ?? '');
            $keywords = implode(' ', array_filter([
                $product_data['name'],
                $product_data['category'] ?? '',
                $product_data['status'] ?? ''
            ]));
            
            // Check if cache exists
            $existing = $this->db->queryOne(
                "SELECT id FROM meta_product_search_cache WHERE product_id = ?",
                [$product_id]
            );
            
            $cache_data = [
                'product_id' => $product_id,
                'search_text' => $search_text,
                'keywords' => $keywords
            ];
            
            if ($existing) {
                $this->db->update('meta_product_search_cache', $cache_data, 
                    ['product_id' => $product_id]);
            } else {
                $this->db->insert('meta_product_search_cache', $cache_data);
            }
            
        } catch (Exception $e) {
            return false;
        }
    }
    
    /**
     * Start sync log
     */
    private function startSyncLog($sync_type) {
        $result = $this->db->insert('meta_sync_logs', [
            'sync_type' => $sync_type,
            'status' => 'in_progress',
            'started_at' => date('Y-m-d H:i:s')
        ]);
        
        if ($result['success']) {
            $this->sync_log_id = $result['id'];
        }
    }
    
    /**
     * Complete sync log
     */
    private function completeSyncLog($synced, $updated, $failed) {
        $this->db->update('meta_sync_logs', [
            'status' => 'completed',
            'products_synced' => $synced,
            'products_updated' => $updated,
            'products_failed' => $failed,
            'completed_at' => date('Y-m-d H:i:s')
        ], ['id' => $this->sync_log_id]);
    }
    
    /**
     * Log error
     */
    private function logError($message) {
        if ($this->sync_log_id) {
            $this->db->update('meta_sync_logs', [
                'status' => 'error',
                'error_message' => $message,
                'completed_at' => date('Y-m-d H:i:s')
            ], ['id' => $this->sync_log_id]);
        }
    }
}
?>
