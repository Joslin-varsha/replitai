<?php
/**
 * Meta Commerce API Endpoint (PHP/Laravel Ready)
 * Provides REST API for product search and retrieval
 * 
 * Usage:
 * GET /search?q=batman+shirts&limit=10
 * GET /product/123
 * GET /search?q=shirt&min_price=10&max_price=100&category=clothing
 */

header('Content-Type: application/json');

// Load classes
require_once __DIR__ . '/DatabaseConnection.php';
require_once __DIR__ . '/ProductSearch.php';

// Configuration from environment
$config = [
    'db_host' => getenv('DB_HOST') ?: 'localhost',
    'db_name' => getenv('DB_NAME') ?: 'meta_commerce',
    'db_user' => getenv('DB_USER') ?: 'postgres',
    'db_password' => getenv('DB_PASSWORD') ?: ''
];

try {
    // Initialize database
    $db = new DatabaseConnection(
        $config['db_host'],
        $config['db_name'],
        $config['db_user'],
        $config['db_password']
    );
    
    // Initialize search
    $search = new ProductSearch($db);
    
    // Route handling
    $method = $_SERVER['REQUEST_METHOD'];
    $path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
    $path = preg_replace('/^\/meta_commerce\//', '', $path);
    
    // API Routes
    if ($path === '' && $method === 'GET') {
        // Status endpoint
        $products_count = $db->queryOne("SELECT COUNT(*) as count FROM meta_products");
        echo json_encode([
            'success' => true,
            'status' => 'running',
            'version' => '1.0',
            'total_products' => $products_count['count'] ?? 0
        ]);
        
    } elseif ($path === 'search' && $method === 'GET') {
        // Search endpoint
        $query = $_GET['q'] ?? '';
        $limit = isset($_GET['limit']) ? (int)$_GET['limit'] : 10;
        
        if (empty($query)) {
            http_response_code(400);
            echo json_encode([
                'success' => false,
                'error' => 'Search query required'
            ]);
            exit;
        }
        
        // Check for filters (advanced)
        $filters = [];
        if (isset($_GET['min_price'])) {
            $filters['min_price'] = (float)$_GET['min_price'];
        }
        if (isset($_GET['max_price'])) {
            $filters['max_price'] = (float)$_GET['max_price'];
        }
        if (isset($_GET['category'])) {
            $filters['category'] = isset($_GET['category']) ? $_GET['category'] : '';
        }
        if (isset($_GET['variant'])) {
            $filters['variant_value'] = isset($_GET['variant']) ? $_GET['variant'] : '';
        }
        
        if (!empty($filters)) {
            $result = $search->searchWithFilters($query, $filters, (int)$limit);
        } else {
            $result = $search->search($query, (int)$limit);
        }
        
        echo json_encode($result);
        
    } elseif (preg_match('/^product\/(\d+)$/', $path, $matches) && $method === 'GET') {
        // Product details endpoint
        $product_id = (int)$matches[1];
        $result = $search->getProductDetails($product_id);
        echo json_encode($result);
        
    } elseif ($path === 'catalog/products' && $method === 'GET') {
        // List all products endpoint
        $limit = isset($_GET['limit']) ? (int)$_GET['limit'] : 50;
        $offset = isset($_GET['offset']) ? (int)$_GET['offset'] : 0;
        
        $products = $db->query(
            "SELECT * FROM meta_products WHERE status = 'active' ORDER BY name LIMIT ? OFFSET ?",
            [$limit, $offset]
        );
        
        $total = $db->queryOne("SELECT COUNT(*) as count FROM meta_products WHERE status = 'active'");
        
        echo json_encode([
            'success' => true,
            'products' => $products ?: [],
            'total' => $total['count'] ?? 0,
            'limit' => $limit,
            'offset' => $offset
        ]);
        
    } elseif ($path === 'catalog' && $method === 'GET') {
        // Get catalog details
        $catalog = $db->queryOne("SELECT * FROM meta_catalogs ORDER BY created_at DESC LIMIT 1");
        
        if ($catalog) {
            echo json_encode([
                'success' => true,
                'catalog' => $catalog
            ]);
        } else {
            http_response_code(404);
            echo json_encode([
                'success' => false,
                'error' => 'No catalog found'
            ]);
        }
        
    } elseif ($path === 'sync/stats' && $method === 'GET') {
        // Sync statistics
        $stats = $db->queryOne("SELECT * FROM meta_sync_logs ORDER BY created_at DESC LIMIT 1");
        
        echo json_encode([
            'success' => true,
            'last_sync' => $stats ?: null
        ]);
        
    } else {
        http_response_code(404);
        echo json_encode([
            'success' => false,
            'error' => 'Endpoint not found'
        ]);
    }
    
    $db->close();
    
} catch (Exception $e) {
    http_response_code(500);
    echo json_encode([
        'success' => false,
        'error' => $e->getMessage()
    ]);
}
?>
