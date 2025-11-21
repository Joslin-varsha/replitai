<?php
/**
 * Meta Commerce API Client
 * Handles all communication with Meta Catalog API
 * 
 * Usage:
 * $meta = new MetaCommerceAPI($access_token, $catalog_id);
 * $products = $meta->getCatalogProducts();
 */

class MetaCommerceAPI {
    private $access_token;
    private $catalog_id;
    private $api_version = 'v18.0';
    private $base_url = 'https://graph.instagram.com';
    
    public function __construct($access_token, $catalog_id) {
        $this->access_token = $access_token;
        $this->catalog_id = $catalog_id;
    }
    
    /**
     * Get all products from a catalog
     */
    public function getCatalogProducts($limit = 100, $after = null) {
        $url = "{$this->base_url}/{$this->api_version}/{$this->catalog_id}/products";
        
        $params = [
            'access_token' => $this->access_token,
            'limit' => $limit,
            'fields' => 'id,name,description,price,image_url,category,status,updated_time'
        ];
        
        if ($after) {
            $params['after'] = $after;
        }
        
        return $this->makeRequest('GET', $url, $params);
    }
    
    /**
     * Get specific product with all attributes
     */
    public function getProduct($product_id) {
        $url = "{$this->base_url}/{$this->api_version}/{$product_id}";
        
        $params = [
            'access_token' => $this->access_token,
            'fields' => 'id,name,description,price,image_url,category,status,updated_time,variants,attributes'
        ];
        
        return $this->makeRequest('GET', $url, $params);
    }
    
    /**
     * Get product attributes (Advanced configuration)
     */
    public function getProductAttributes($product_id) {
        $url = "{$this->base_url}/{$this->api_version}/{$product_id}";
        
        $params = [
            'access_token' => $this->access_token,
            'fields' => 'attributes'
        ];
        
        return $this->makeRequest('GET', $url, $params);
    }
    
    /**
     * Get catalog details
     */
    public function getCatalogDetails() {
        $url = "{$this->base_url}/{$this->api_version}/{$this->catalog_id}";
        
        $params = [
            'access_token' => $this->access_token,
            'fields' => 'id,name,description,product_count'
        ];
        
        return $this->makeRequest('GET', $url, $params);
    }
    
    /**
     * Search products in catalog
     */
    public function searchProducts($query) {
        $url = "{$this->base_url}/{$this->api_version}/{$this->catalog_id}/product_search";
        
        $params = [
            'access_token' => $this->access_token,
            'q' => $query,
            'fields' => 'id,name,price,image_url'
        ];
        
        return $this->makeRequest('GET', $url, $params);
    }
    
    /**
     * Make HTTP request to Meta API
     */
    private function makeRequest($method, $url, $params) {
        $curl = curl_init();
        
        if ($method === 'GET') {
            $url .= '?' . http_build_query($params);
        }
        
        curl_setopt_array($curl, [
            CURLOPT_URL => $url,
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_TIMEOUT => 30,
            CURLOPT_HTTP_VERSION => CURL_HTTP_VERSION_1_1,
            CURLOPT_CUSTOMREQUEST => $method,
            CURLOPT_HTTPHEADER => [
                'Content-Type: application/json'
            ]
        ]);
        
        $response = curl_exec($curl);
        $http_code = curl_getinfo($curl, CURLINFO_HTTP_CODE);
        $error = curl_error($curl);
        curl_close($curl);
        
        if ($error) {
            return [
                'success' => false,
                'error' => $error
            ];
        }
        
        $data = json_decode($response, true);
        
        return [
            'success' => ($http_code === 200),
            'http_code' => $http_code,
            'data' => $data
        ];
    }
}
?>
