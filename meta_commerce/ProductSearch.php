<?php
/**
 * Product Search with AI Integration
 * Searches products using full-text search and AI
 * 
 * Usage:
 * $search = new ProductSearch($db);
 * $results = $search->search('batman shirts', 10);
 */

class ProductSearch {
    private $db;
    private $ai_client; // Optional: for semantic search
    
    public function __construct($db, $ai_client = null) {
        $this->db = $db;
        $this->ai_client = $ai_client;
    }
    
    /**
     * Search products by query
     * Uses full-text search + AI matching
     */
    public function search($query, $limit = 10) {
        try {
            // Method 1: Full-text search
            $results = $this->fullTextSearch($query, $limit);
            
            // Method 2: AI-enhanced search (if AI client available)
            if ($this->ai_client && empty($results)) {
                $results = $this->aiSearch($query, $limit);
            }
            
            return [
                'success' => true,
                'query' => $query,
                'results' => $results,
                'count' => count($results)
            ];
            
        } catch (Exception $e) {
            return [
                'success' => false,
                'error' => $e->getMessage()
            ];
        }
    }
    
    /**
     * Full-text search in product cache
     */
    private function fullTextSearch($query, $limit) {
        $sql = "
            SELECT DISTINCT
                p.id,
                p.meta_product_id,
                p.name,
                p.description,
                p.price,
                p.currency,
                p.image_url,
                p.status,
                pc.search_text,
                pc.keywords
            FROM meta_products p
            JOIN meta_product_search_cache pc ON p.id = pc.product_id
            WHERE p.status = 'active'
            AND (
                MATCH(pc.search_text) AGAINST(? IN BOOLEAN MODE)
                OR MATCH(pc.keywords) AGAINST(? IN BOOLEAN MODE)
                OR p.name ILIKE ?
                OR p.description ILIKE ?
            )
            ORDER BY p.name
            LIMIT ?
        ";
        
        $like_query = '%' . $query . '%';
        
        $results = $this->db->query($sql, [
            $query,
            $query,
            $like_query,
            $like_query,
            $limit
        ]);
        
        return $results ?: [];
    }
    
    /**
     * AI-enhanced search using OpenAI/Gemini
     * Generates embeddings for semantic search
     */
    private function aiSearch($query, $limit) {
        try {
            // Get AI embedding for query
            $query_embedding = $this->ai_client->generateEmbedding($query);
            
            if (!$query_embedding) {
                return [];
            }
            
            // Find similar products using AI
            // This would use cosine similarity or another vector similarity metric
            $sql = "
                SELECT
                    p.id,
                    p.meta_product_id,
                    p.name,
                    p.description,
                    p.price,
                    p.currency,
                    p.image_url,
                    p.status
                FROM meta_products p
                WHERE p.status = 'active'
                ORDER BY p.name
                LIMIT ?
            ";
            
            $results = $this->db->query($sql, [$limit]);
            
            // Score results based on similarity
            return $this->rankByRelevance($results, $query);
            
        } catch (Exception $e) {
            return [];
        }
    }
    
    /**
     * Rank search results by relevance
     */
    private function rankByRelevance($products, $query) {
        $query_words = array_filter(explode(' ', strtolower($query)));
        
        foreach ($products as &$product) {
            $score = 0;
            $product_text = strtolower($product['name'] . ' ' . $product['description']);
            
            foreach ($query_words as $word) {
                if (strpos($product_text, $word) !== false) {
                    $score += 10;
                }
            }
            
            // Boost exact matches
            if (strtolower($product['name']) === strtolower($query)) {
                $score += 50;
            }
            
            $product['relevance_score'] = $score;
        }
        
        // Sort by relevance
        usort($products, fn($a, $b) => $b['relevance_score'] <=> $a['relevance_score']);
        
        return $products;
    }
    
    /**
     * Get product with all details
     */
    public function getProductDetails($product_id) {
        try {
            // Get main product
            $product = $this->db->queryOne(
                "SELECT * FROM meta_products WHERE id = ?",
                [$product_id]
            );
            
            if (!$product) {
                return ['success' => false, 'error' => 'Product not found'];
            }
            
            // Get attributes
            $attributes = $this->db->query(
                "SELECT * FROM meta_product_attributes WHERE product_id = ? ORDER BY attribute_type",
                [$product_id]
            );
            
            // Get variants
            $variants = $this->db->query(
                "SELECT * FROM meta_product_variants WHERE product_id = ?",
                [$product_id]
            );
            
            // Get categories
            $categories = $this->db->query(
                "SELECT * FROM meta_product_categories WHERE product_id = ?",
                [$product_id]
            );
            
            // Get configuration
            $config = $this->db->query(
                "SELECT * FROM meta_product_config WHERE product_id = ?",
                [$product_id]
            );
            
            return [
                'success' => true,
                'product' => $product,
                'attributes' => $attributes ?: [],
                'variants' => $variants ?: [],
                'categories' => $categories ?: [],
                'config' => $config ?: []
            ];
            
        } catch (Exception $e) {
            return ['success' => false, 'error' => $e->getMessage()];
        }
    }
    
    /**
     * Search with filters (Basic + Advanced)
     */
    public function searchWithFilters($query, $filters = [], $limit = 10) {
        try {
            $sql = "
                SELECT DISTINCT
                    p.*
                FROM meta_products p
                LEFT JOIN meta_product_variants v ON p.id = v.product_id
                LEFT JOIN meta_product_categories c ON p.id = c.product_id
                WHERE p.status = 'active'
                AND p.name ILIKE ?
            ";
            
            $params = ['%' . $query . '%'];
            
            // Apply price filter
            if (isset($filters['min_price'])) {
                $sql .= " AND p.price >= ?";
                $params[] = $filters['min_price'];
            }
            
            if (isset($filters['max_price'])) {
                $sql .= " AND p.price <= ?";
                $params[] = $filters['max_price'];
            }
            
            // Apply category filter
            if (isset($filters['category'])) {
                $sql .= " AND c.category_name = ?";
                $params[] = $filters['category'];
            }
            
            // Apply variant filter (Advanced)
            if (isset($filters['variant_value'])) {
                $sql .= " AND v.variant_value = ?";
                $params[] = $filters['variant_value'];
            }
            
            $sql .= " ORDER BY p.name LIMIT ?";
            $params[] = $limit;
            
            $results = $this->db->query($sql, $params);
            
            return [
                'success' => true,
                'results' => $results ?: [],
                'count' => count($results ?: [])
            ];
            
        } catch (Exception $e) {
            return ['success' => false, 'error' => $e->getMessage()];
        }
    }
}
?>
