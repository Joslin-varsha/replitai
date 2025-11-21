<?php
/**
 * Product Sync Manager - MySQLi Version
 * Syncs products from Meta API to MySQL
 */

class ProductSync {
    private $db;
    private $meta_api;
    
    public function __construct($db, $meta_api) {
        $this->db = $db;
        $this->meta_api = $meta_api;
    }
    
    public function syncAllProducts() {
        echo "[INFO] Starting product sync...\n";
        
        try {
            // Get catalog details
            $catalog = $this->meta_api->getCatalogDetails();
            if (!$catalog['success']) {
                echo "[ERROR] Failed to fetch catalog details\n";
                return false;
            }
            
            // Upsert catalog
            $this->upsertCatalog($catalog['data']);
            
            $products_synced = 0;
            $products_updated = 0;
            $after = null;
            
            do {
                $result = $this->meta_api->getCatalogProducts(100, $after);
                
                if (!$result['success']) {
                    echo "[ERROR] Failed to fetch products\n";
                    break;
                }
                
                $products = $result['data']['data'] ?? [];
                
                foreach ($products as $product) {
                    $is_new = $this->syncProduct($product);
                    
                    if ($is_new) {
                        $products_synced++;
                    } else {
                        $products_updated++;
                    }
                }
                
                $after = $result['data']['paging']['cursors']['after'] ?? null;
                
            } while ($after);
            
            echo "[SUCCESS] Synced: {$products_synced}, Updated: {$products_updated}\n";
            return true;
            
        } catch (Exception $e) {
            echo "[ERROR] " . $e->getMessage() . "\n";
            return false;
        }
    }
    
    private function syncProduct($product_data) {
        try {
            $meta_id = $product_data['id'];
            $name = $this->db->escape($product_data['name'] ?? 'Unnamed');
            $description = $this->db->escape($product_data['description'] ?? '');
            $price = $product_data['price'] ?? 0;
            $image_url = $this->db->escape($product_data['image_url'] ?? '');
            $status = $this->db->escape($product_data['status'] ?? 'active');
            
            // Check if exists
            $check = $this->db->query("SELECT id FROM meta_products WHERE meta_product_id = '{$meta_id}' LIMIT 1");
            
            if ($check->num_rows > 0) {
                // Update
                $sql = "UPDATE meta_products SET name = '{$name}', description = '{$description}', price = {$price}, image_url = '{$image_url}', status = '{$status}', last_synced_at = NOW() WHERE meta_product_id = '{$meta_id}'";
                $this->db->query($sql);
                return false;
            } else {
                // Insert
                $sql = "INSERT INTO meta_products (meta_product_id, name, description, price, image_url, status, last_synced_at) VALUES ('{$meta_id}', '{$name}', '{$description}', {$price}, '{$image_url}', '{$status}', NOW())";
                $this->db->query($sql);
                $product_id = $this->db->lastInsertId();
                
                // Update search cache
                $this->updateSearchCache($product_id, $product_data);
                return true;
            }
            
        } catch (Exception $e) {
            echo "[ERROR] Sync failed: " . $e->getMessage() . "\n";
            return false;
        }
    }
    
    private function upsertCatalog($catalog_data) {
        try {
            $meta_id = $catalog_data['id'];
            $name = $this->db->escape($catalog_data['name'] ?? 'Unnamed Catalog');
            
            $check = $this->db->query("SELECT id FROM meta_catalogs WHERE meta_catalog_id = '{$meta_id}' LIMIT 1");
            
            if ($check->num_rows > 0) {
                $sql = "UPDATE meta_catalogs SET name = '{$name}', last_synced_at = NOW() WHERE meta_catalog_id = '{$meta_id}'";
            } else {
                $sql = "INSERT INTO meta_catalogs (meta_catalog_id, name, last_synced_at) VALUES ('{$meta_id}', '{$name}', NOW())";
            }
            
            $this->db->query($sql);
        } catch (Exception $e) {
            return false;
        }
    }
    
    private function updateSearchCache($product_id, $product_data) {
        try {
            $name = $this->db->escape($product_data['name'] ?? '');
            $description = $this->db->escape($product_data['description'] ?? '');
            $keywords = $this->db->escape($name . ' ' . ($product_data['category'] ?? ''));
            
            $search_text = $this->db->escape($name . ' ' . $description);
            
            $sql = "INSERT INTO meta_product_search_cache (product_id, search_text, keywords) VALUES ({$product_id}, '{$search_text}', '{$keywords}')";
            $this->db->query($sql);
        } catch (Exception $e) {
            return false;
        }
    }
}
?>
