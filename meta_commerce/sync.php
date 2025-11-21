<?php
/**
 * Meta Commerce Sync Script - MySQLi Version
 * Syncs products from Meta API to MySQL
 * 
 * Usage: php sync.php
 * Environment variables:
 * - DB_HOST, DB_USER, DB_PASSWORD, DB_NAME
 * - META_ACCESS_TOKEN, META_CATALOG_ID
 */

// Configuration
$config = [
    'db_host' => getenv('DB_HOST') ?: 'localhost',
    'db_user' => getenv('DB_USER') ?: 'root',
    'db_password' => getenv('DB_PASSWORD') ?: '',
    'db_name' => getenv('DB_NAME') ?: 'meta_commerce',
    'meta_token' => getenv('META_ACCESS_TOKEN'),
    'meta_catalog' => getenv('META_CATALOG_ID')
];

// Validate config
if (!$config['meta_token'] || !$config['meta_catalog']) {
    die("ERROR: META_ACCESS_TOKEN and META_CATALOG_ID required\n");
}

// Load classes
require_once __DIR__ . '/db.php';
require_once __DIR__ . '/MetaCommerceAPI.php';
require_once __DIR__ . '/ProductSync.php';

try {
    echo "[INFO] Connecting to MySQL database...\n";
    
    // Connect to database
    $db = new Database(
        $config['db_host'],
        $config['db_user'],
        $config['db_password'],
        $config['db_name']
    );
    
    echo "[INFO] Initializing Meta API...\n";
    
    // Initialize Meta API
    $meta_api = new MetaCommerceAPI(
        $config['meta_token'],
        $config['meta_catalog']
    );
    
    echo "[INFO] Starting sync...\n";
    
    // Initialize and run sync
    $sync = new ProductSync($db, $meta_api);
    $result = $sync->syncAllProducts();
    
    if ($result) {
        echo "[SUCCESS] Sync completed\n";
    } else {
        echo "[ERROR] Sync failed\n";
    }
    
    // Get stats
    $count_result = $db->query("SELECT COUNT(*) as total FROM meta_products");
    if ($count_result) {
        $row = $count_result->fetch_assoc();
        echo "Total products: " . $row['total'] . "\n";
    }
    
    $db->close();
    
} catch (Exception $e) {
    echo "[ERROR] " . $e->getMessage() . "\n";
    exit(1);
}
?>
