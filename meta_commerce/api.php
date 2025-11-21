<?php
/**
 * Meta Commerce API - MySQLi Version
 * REST API for product search and retrieval
 * 
 * Usage:
 * GET /search?q=batman&limit=10
 * GET /product/123
 */

header('Content-Type: application/json');

// Configuration
$config = [
    'db_host' => getenv('DB_HOST') ?: 'localhost',
    'db_user' => getenv('DB_USER') ?: 'root',
    'db_password' => getenv('DB_PASSWORD') ?: '',
    'db_name' => getenv('DB_NAME') ?: 'meta_commerce'
];

// Load classes
require_once __DIR__ . '/db.php';
require_once __DIR__ . '/ProductSearch.php';

try {
    // Connect to database
    $db = new Database(
        $config['db_host'],
        $config['db_user'],
        $config['db_password'],
        $config['db_name']
    );
    
    // Initialize search
    $search = new ProductSearch($db);
    
    // Parse request
    $method = $_SERVER['REQUEST_METHOD'];
    $path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
    $path = preg_replace('/^\/meta_commerce\/(api\.php)?/', '', $path);
    $path = trim($path, '/');
    
    // Route handling
    if (empty($path) && $method === 'GET') {
        // Status endpoint
        $count_result = $db->query("SELECT COUNT(*) as count FROM meta_products");
        $row = $count_result->fetch_assoc();
        
        echo json_encode([
            'success' => true,
            'status' => 'running',
            'version' => '1.0',
            'total_products' => $row['count'] ?? 0
        ]);
        
    } elseif ($path === 'search' && $method === 'GET') {
        // Search endpoint
        $query = $_GET['q'] ?? '';
        $limit = (int)($_GET['limit'] ?? 10);
        
        if (empty($query)) {
            echo json_encode([
                'success' => false,
                'error' => 'Search query required (q parameter)'
            ]);
            exit;
        }
        
        $result = $search->search($query, $limit);
        echo json_encode($result);
        
    } elseif (preg_match('/^product\/(\d+)$/', $path, $matches) && $method === 'GET') {
        // Product details endpoint
        $product_id = (int)$matches[1];
        $result = $search->getProduct($product_id);
        echo json_encode($result);
        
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
