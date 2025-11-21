<?php
/**
 * Product Sync Manager
 * Syncs products from Meta API to database
 * Handles basic and advanced configurations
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
            
            $this->completeSyncLog($products_synced, $products_updated, 0);
            return true;
            
        } catch (Exception $e) {
            $this->logError($e->getMessage());
            return false;
        }
    }
    
    /**
     * Sync single product with all attributes
     */
    public function syncProduct($product_data) {
        try {
            $meta_id = $product_data['id'];
            $catalog_id = $product_data['catalog_id'] ?? '';
            
            // Check if product exists
            $existing = $this->db->queryOne(
                "SELECT id FROM meta_products WHERE meta_product_id = ?",
                [$meta_id]
            );
            
            $is_new = empty($existing);
            
            // Upsert product
            $product_insert_data = [
                'meta_product_id' => $meta_id,
                'catalog_id' => $catalog_id,
                'name' => $product_data['name'] ?? '',
                'description' => $product_data['description'] ?? '',
                'price' => $product_data['price'] ?? 0,
                'currency' => $product_data['currency'] ?? 'USD',
                'image_url' => $product_data['image_url'] ?? '',
                'status' => $product_data['status'] ?? 'active',
                'last_synced_at' => date('Y-m-d H:i:s')
            ];
            
            if ($is_new) {
                $result = $this->db->insert('meta_products', $product_insert_data);
                $product_id = $result['id'];
            } else {
                $product_id = $existing['id'];
                $this->db->update('meta_products', $product_insert_data, ['id' => $product_id]);
            }
            
            // Sync attributes (Basic)
            $this->syncProductAttributes($product_id, $product_data);
            
            // Sync variants (Advanced)
            if (isset($product_data['variants'])) {
                $this->syncProductVariants($product_id, $product_data['variants']);
            }
            
            // Sync categories (Advanced)
            if (isset($product_data['category'])) {
                $this->syncProductCategory($product_id, $product_data['category']);
            }
            
            // Update search cache
            $this->updateSearchCache($product_id, $product_data);
            
            return ['success' => true, 'is_new' => $is_new, 'product_id' => $product_id];
            
        } catch (Exception $e) {
            return ['success' => false, 'error' => $e->getMessage(), 'is_new' => false];
        }
    }
    
    /**
     * Sync basic product attributes
     */
    private function syncProductAttributes($product_id, $product_data) {
        $basic_attributes = [
            'name' => $product_data['name'] ?? '',
            'description' => $product_data['description'] ?? '',
            'price' => $product_data['price'] ?? '',
            'status' => $product_data['status'] ?? 'active',
            'updated_time' => $product_data['updated_time'] ?? ''
        ];
        
        // Clear existing basic attributes
        $this->db->delete('meta_product_attributes', ['product_id' => $product_id]);
        
        // Insert basic attributes
        foreach ($basic_attributes as $name => $value) {
            $this->db->insert('meta_product_attributes', [
                'product_id' => $product_id,
                'attribute_name' => $name,
                'attribute_value' => $value,
                'attribute_type' => 'basic'
            ]);
        }
        
        // Advanced attributes from API
        if (isset($product_data['attributes']) && is_array($product_data['attributes'])) {
            foreach ($product_data['attributes'] as $attr) {
                $this->db->insert('meta_product_attributes', [
                    'product_id' => $product_id,
                    'attribute_name' => $attr['name'] ?? '',
                    'attribute_value' => $attr['value'] ?? '',
                    'attribute_type' => 'advanced'
                ]);
            }
        }
    }
    
    /**
     * Sync product variants (Advanced configuration)
     */
    private function syncProductVariants($product_id, $variants) {
        // Clear existing variants
        $this->db->delete('meta_product_variants', ['product_id' => $product_id]);
        
        foreach ($variants as $variant) {
            $this->db->insert('meta_product_variants', [
                'product_id' => $product_id,
                'variant_sku' => $variant['sku'] ?? '',
                'variant_name' => $variant['name'] ?? '',
                'variant_type' => $variant['type'] ?? '',
                'variant_value' => $variant['value'] ?? '',
                'price' => $variant['price'] ?? 0,
                'quantity_in_stock' => $variant['quantity'] ?? 0
            ]);
        }
    }
    
    /**
     * Sync product categories (Advanced configuration)
     */
    private function syncProductCategory($product_id, $category) {
        // Clear existing categories
        $this->db->delete('meta_product_categories', ['product_id' => $product_id]);
        
        // Insert category
        $this->db->insert('meta_product_categories', [
            'product_id' => $product_id,
            'category_name' => $category
        ]);
    }
    
    /**
     * Update search cache for AI search
     */
    private function updateSearchCache($product_id, $product_data) {
        // Clear existing cache
        $this->db->delete('meta_product_search_cache', ['product_id' => $product_id]);
        
        // Build search text
        $search_text = implode(' ', [
            $product_data['name'] ?? '',
            $product_data['description'] ?? '',
            $product_data['category'] ?? ''
        ]);
        
        // Build keywords
        $keywords = array_filter([
            $product_data['name'] ?? '',
            $product_data['category'] ?? '',
            isset($product_data['attributes']) ? implode(' ', array_map(fn($a) => $a['value'] ?? '', $product_data['attributes'])) : ''
        ]);
        $keywords = implode(' ', $keywords);
        
        // Insert into cache
        $this->db->insert('meta_product_search_cache', [
            'product_id' => $product_id,
            'search_text' => $search_text,
            'keywords' => $keywords
        ]);
    }
    
    /**
     * Upsert catalog
     */
    private function upsertCatalog($catalog_data) {
        $existing = $this->db->queryOne(
            "SELECT id FROM meta_catalogs WHERE meta_catalog_id = ?",
            [$catalog_data['id']]
        );
        
        $data = [
            'meta_catalog_id' => $catalog_data['id'],
            'name' => $catalog_data['name'] ?? '',
            'description' => $catalog_data['description'] ?? '',
            'product_count' => $catalog_data['product_count'] ?? 0,
            'last_synced_at' => date('Y-m-d H:i:s')
        ];
        
        if (empty($existing)) {
            $this->db->insert('meta_catalogs', $data);
        } else {
            $this->db->update('meta_catalogs', $data, ['id' => $existing['id']]);
        }
    }
    
    /**
     * Start sync log
     */
    private function startSyncLog($sync_type) {
        $result = $this->db->insert('meta_sync_logs', [
            'sync_type' => $sync_type,
            'status' => 'running',
            'started_at' => date('Y-m-d H:i:s')
        ]);
        
        $this->sync_log_id = $result['id'];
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
    private function logError($error) {
        if ($this->sync_log_id) {
            $this->db->update('meta_sync_logs', [
                'status' => 'failed',
                'error_message' => $error,
                'completed_at' => date('Y-m-d H:i:s')
            ], ['id' => $this->sync_log_id]);
        }
    }
}
?>
