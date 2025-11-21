<?php
/**
 * Product Search - MySQLi Version
 * Searches products using full-text search
 */

class ProductSearch {
    private $db;
    
    public function __construct($db) {
        $this->db = $db;
    }
    
    public function search($query, $limit = 10) {
        try {
            $query = $this->db->escape($query);
            
            $sql = "SELECT p.id, p.meta_product_id, p.name, p.description, p.price, p.image_url, p.status
                    FROM meta_products p
                    WHERE p.status = 'active'
                    AND (p.name LIKE '%{$query}%' OR p.description LIKE '%{$query}%')
                    ORDER BY p.name
                    LIMIT {$limit}";
            
            $result = $this->db->query($sql);
            $products = [];
            
            if ($result) {
                while ($row = $result->fetch_assoc()) {
                    $products[] = $row;
                }
            }
            
            return [
                'success' => true,
                'query' => $query,
                'results' => $products,
                'count' => count($products)
            ];
            
        } catch (Exception $e) {
            return [
                'success' => false,
                'error' => $e->getMessage()
            ];
        }
    }
    
    public function getProduct($product_id) {
        try {
            $product_id = (int)$product_id;
            
            $sql = "SELECT * FROM meta_products WHERE id = {$product_id} LIMIT 1";
            $result = $this->db->query($sql);
            
            if (!$result || $result->num_rows === 0) {
                return ['success' => false, 'error' => 'Product not found'];
            }
            
            $product = $result->fetch_assoc();
            
            // Get variants
            $variants_sql = "SELECT * FROM meta_product_variants WHERE product_id = {$product_id}";
            $variants_result = $this->db->query($variants_sql);
            $variants = [];
            
            if ($variants_result) {
                while ($row = $variants_result->fetch_assoc()) {
                    $variants[] = $row;
                }
            }
            
            // Get attributes
            $attributes_sql = "SELECT * FROM meta_product_attributes WHERE product_id = {$product_id}";
            $attributes_result = $this->db->query($attributes_sql);
            $attributes = [];
            
            if ($attributes_result) {
                while ($row = $attributes_result->fetch_assoc()) {
                    $attributes[] = $row;
                }
            }
            
            return [
                'success' => true,
                'product' => $product,
                'variants' => $variants,
                'attributes' => $attributes
            ];
            
        } catch (Exception $e) {
            return ['success' => false, 'error' => $e->getMessage()];
        }
    }
}
?>
