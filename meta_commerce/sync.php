<?php
/**
 * Meta Commerce Product Sync Script
 * Syncs all products from Meta API to local database
 * 
 * Usage:
 * php sync.php --access-token=YOUR_TOKEN --catalog-id=YOUR_CATALOG_ID
 * 
 * Or configure environment variables:
 * META_ACCESS_TOKEN=your_token
 * META_CATALOG_ID=your_catalog_id
 * DB_HOST=localhost
 * DB_NAME=commerce_db
 * DB_USER=postgres
 * DB_PASSWORD=password
 */

// Load configuration from environment
$config = [
    'meta_access_token' => getenv('META_ACCESS_TOKEN'),
    'meta_catalog_id' => getenv('META_CATALOG_ID'),
    'db_host' => getenv('DB_HOST') ?: 'localhost',
    'db_name' => getenv('DB_NAME') ?: 'meta_commerce',
    'db_user' => getenv('DB_USER') ?: 'postgres',
    'db_password' => getenv('DB_PASSWORD') ?: ''
];

// Parse command line arguments
$options = getopt('', ['access-token:', 'catalog-id:', 'host:', 'database:', 'user:', 'password:']);

if (isset($options['access-token'])) {
    $config['meta_access_token'] = $options['access-token'];
}
if (isset($options['catalog-id'])) {
    $config['meta_catalog_id'] = $options['catalog-id'];
}
if (isset($options['host'])) {
    $config['db_host'] = $options['host'];
}
if (isset($options['database'])) {
    $config['db_name'] = $options['database'];
}
if (isset($options['user'])) {
    $config['db_user'] = $options['user'];
}
if (isset($options['password'])) {
    $config['db_password'] = $options['password'];
}

// Validate configuration
if (!$config['meta_access_token'] || !$config['meta_catalog_id']) {
    die("ERROR: META_ACCESS_TOKEN and META_CATALOG_ID required\n");
}

// Load classes
require_once __DIR__ . '/MetaCommerceAPI.php';
require_once __DIR__ . '/DatabaseConnection.php';
require_once __DIR__ . '/ProductSync.php';

// Initialize
echo "[INFO] Starting Meta Commerce Sync\n";
echo "[INFO] Catalog ID: {$config['meta_catalog_id']}\n";

try {
    // Connect to database
    echo "[INFO] Connecting to database...\n";
    $db = new DatabaseConnection(
        $config['db_host'],
        $config['db_name'],
        $config['db_user'],
        $config['db_password']
    );
    echo "[OK] Database connected\n";
    
    // Initialize Meta API
    echo "[INFO] Initializing Meta API client...\n";
    $meta_api = new MetaCommerceAPI(
        $config['meta_access_token'],
        $config['meta_catalog_id']
    );
    echo "[OK] Meta API client ready\n";
    
    // Start sync
    echo "[INFO] Starting product sync...\n";
    $sync = new ProductSync($db, $meta_api);
    
    $start_time = time();
    $result = $sync->syncAllProducts();
    $elapsed = time() - $start_time;
    
    if ($result) {
        echo "[SUCCESS] Product sync completed in {$elapsed} seconds\n";
    } else {
        echo "[ERROR] Product sync failed\n";
    }
    
    // Get sync stats
    $logs = $db->query("SELECT * FROM meta_sync_logs ORDER BY created_at DESC LIMIT 1");
    if ($logs && !isset($logs[0]['error'])) {
        $log = $logs[0];
        echo "\n=== SYNC REPORT ===\n";
        echo "Status: {$log['status']}\n";
        echo "Products Synced: {$log['products_synced']}\n";
        echo "Products Updated: {$log['products_updated']}\n";
        echo "Products Failed: {$log['products_failed']}\n";
        if (!empty($log['error_message'])) {
            echo "Error: {$log['error_message']}\n";
        }
    }
    
    // Get product count
    $count_result = $db->queryOne("SELECT COUNT(*) as total FROM meta_products");
    if ($count_result && !isset($count_result['error'])) {
        echo "\nTotal products in database: {$count_result['total']}\n";
    }
    
    $db->close();
    
} catch (Exception $e) {
    echo "[ERROR] {$e->getMessage()}\n";
    exit(1);
}

echo "\n[INFO] Sync script completed\n";
?>
