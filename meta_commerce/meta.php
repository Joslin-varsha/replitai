<?php
/**
 * Meta Commerce - Single File Function-Based System
 * All functions in one file - simple & clean
 * 
 * Usage:
 * php meta.php sync              - Sync products from Meta API
 * php -S localhost:8001 -t meta_commerce/
 * Visit: http://localhost:8001/meta.php?action=search&q=batman
 */

// ============ DATABASE FUNCTIONS ============

function dbConnect() {
    $config = [
        'host' => getenv('DB_HOST') ?: 'localhost',
        'user' => getenv('DB_USER') ?: 'root',
        'password' => getenv('DB_PASSWORD') ?: '',
        'database' => getenv('DB_NAME') ?: 'meta_commerce'
    ];
    
    $conn = new mysqli($config['host'], $config['user'], $config['password'], $config['database']);
    
    if ($conn->connect_error) {
        die("Database connection failed: " . $conn->connect_error);
    }
    
    $conn->set_charset("utf8mb4");
    return $conn;
}

function dbEscape($conn, $string) {
    return $conn->real_escape_string($string);
}

function dbQuery($conn, $sql) {
    $result = $conn->query($sql);
    if (!$result) {
        echo "[ERROR] Query failed: " . $conn->error . "\n";
        return false;
    }
    return $result;
}

function dbFetchAll($result) {
    $rows = [];
    if ($result) {
        while ($row = $result->fetch_assoc()) {
            $rows[] = $row;
        }
    }
    return $rows;
}

function dbFetchOne($result) {
    if ($result) {
        return $result->fetch_assoc();
    }
    return null;
}

// ============ META API FUNCTIONS ============

function metaApiCall($method, $endpoint, $params = []) {
    $token = getenv('META_ACCESS_TOKEN');
    
    if (!$token) {
        return ['success' => false, 'error' => 'META_ACCESS_TOKEN not set'];
    }
    
    $url = "https://graph.facebook.com/v21.0" . $endpoint;
    $params['access_token'] = $token;
    
    $ch = curl_init();
    curl_setopt($ch, CURLOPT_URL, $url . '?' . http_build_query($params));
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    curl_setopt($ch, CURLOPT_TIMEOUT, 30);
    
    $response = curl_exec($ch);
    $httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);
    
    $data = json_decode($response, true);
    
    if ($httpCode >= 400) {
        return ['success' => false, 'error' => $data['error']['message'] ?? 'API Error'];
    }
    
    return ['success' => true, 'data' => $data];
}

function metaGetCatalogDetails($catalog_id) {
    return metaApiCall('GET', "/{$catalog_id}", []);
}

function metaGetCatalogProducts($catalog_id, $limit = 100, $after = null) {
    $params = [
        'limit' => $limit,
        'fields' => 'id,name,description,price,image_url,category,status,updated_time,variants,attributes'
    ];
    
    if ($after) {
        $params['after'] = $after;
    }
    
    return metaApiCall('GET', "/{$catalog_id}/products", $params);
}

// ============ PRODUCT SYNC FUNCTIONS ============

function syncAllProducts($conn) {
    $catalog_id = getenv('META_CATALOG_ID');
    
    if (!$catalog_id) {
        echo "[ERROR] META_CATALOG_ID not set\n";
        return false;
    }
    
    echo "[INFO] Starting product sync...\n";
    
    // Get catalog details
    $catalog = metaGetCatalogDetails($catalog_id);
    if (!$catalog['success']) {
        echo "[ERROR] Failed to fetch catalog details\n";
        return false;
    }
    
    upsertCatalog($conn, $catalog['data']);
    
    $products_synced = 0;
    $products_updated = 0;
    $after = null;
    
    do {
        $result = metaGetCatalogProducts($catalog_id, 100, $after);
        
        if (!$result['success']) {
            echo "[ERROR] Failed to fetch products\n";
            break;
        }
        
        $products = $result['data']['data'] ?? [];
        
        foreach ($products as $product) {
            $is_new = syncProduct($conn, $product);
            
            if ($is_new) {
                $products_synced++;
            } else {
                $products_updated++;
            }
        }
        
        $after = $result['data']['paging']['cursors']['after'] ?? null;
        
    } while ($after);
    
    echo "[SUCCESS] Synced: {$products_synced}, Updated: {$products_updated}\n";
    
    // Show final count
    $count_result = dbQuery($conn, "SELECT COUNT(*) as total FROM meta_products");
    $count = dbFetchOne($count_result);
    echo "Total products in database: " . $count['total'] . "\n";
    
    return true;
}

function syncProduct($conn, $product_data) {
    $meta_id = dbEscape($conn, $product_data['id'] ?? '');
    $name = dbEscape($conn, $product_data['name'] ?? 'Unnamed');
    $description = dbEscape($conn, $product_data['description'] ?? '');
    $price = (float)($product_data['price'] ?? 0);
    $image_url = dbEscape($conn, $product_data['image_url'] ?? '');
    $status = dbEscape($conn, $product_data['status'] ?? 'active');
    
    // Check if exists
    $check = dbQuery($conn, "SELECT id FROM meta_products WHERE meta_product_id = '{$meta_id}' LIMIT 1");
    
    if ($check && $check->num_rows > 0) {
        // Update existing
        $existing = dbFetchOne($check);
        $product_id = $existing['id'];
        
        dbQuery($conn, "UPDATE meta_products SET name = '{$name}', description = '{$description}', price = {$price}, image_url = '{$image_url}', status = '{$status}', last_synced_at = NOW() WHERE meta_product_id = '{$meta_id}'");
        
        // Sync variants for existing product
        syncProductVariants($conn, $product_id, $product_data);
        
        return false;
    } else {
        // Insert new
        dbQuery($conn, "INSERT INTO meta_products (meta_product_id, name, description, price, image_url, status, last_synced_at) VALUES ('{$meta_id}', '{$name}', '{$description}', {$price}, '{$image_url}', '{$status}', NOW())");
        
        $product_id = $conn->insert_id;
        updateSearchCache($conn, $product_id, $product_data);
        
        // Sync variants for new product
        syncProductVariants($conn, $product_id, $product_data);
        
        return true;
    }
}

function syncProductVariants($conn, $product_id, $product_data) {
    $variants = $product_data['variants'] ?? [];
    
    if (empty($variants)) {
        return;
    }
    
    // Handle if variants is an array of objects
    if (is_array($variants)) {
        foreach ($variants as $variant) {
            $variant_sku = dbEscape($conn, $variant['id'] ?? $variant['sku'] ?? '');
            $variant_name = dbEscape($conn, $variant['name'] ?? '');
            $variant_type = dbEscape($conn, $variant['type'] ?? 'default');
            $variant_value = dbEscape($conn, $variant['value'] ?? '');
            $variant_price = (float)($variant['price'] ?? 0);
            $quantity = (int)($variant['availability'] ?? $variant['quantity'] ?? 0);
            
            // Check if variant exists
            $check = dbQuery($conn, "SELECT id FROM meta_product_variants WHERE product_id = {$product_id} AND variant_sku = '{$variant_sku}' LIMIT 1");
            
            if ($check && $check->num_rows > 0) {
                // Update variant
                dbQuery($conn, "UPDATE meta_product_variants SET variant_name = '{$variant_name}', variant_type = '{$variant_type}', variant_value = '{$variant_value}', price = {$variant_price}, quantity_in_stock = {$quantity} WHERE product_id = {$product_id} AND variant_sku = '{$variant_sku}'");
            } else {
                // Insert new variant
                dbQuery($conn, "INSERT INTO meta_product_variants (product_id, variant_sku, variant_name, variant_type, variant_value, price, quantity_in_stock) VALUES ({$product_id}, '{$variant_sku}', '{$variant_name}', '{$variant_type}', '{$variant_value}', {$variant_price}, {$quantity})");
            }
        }
    }
}

function upsertCatalog($conn, $catalog_data) {
    $meta_id = dbEscape($conn, $catalog_data['id'] ?? '');
    $name = dbEscape($conn, $catalog_data['name'] ?? 'Unnamed Catalog');
    
    $check = dbQuery($conn, "SELECT id FROM meta_catalogs WHERE meta_catalog_id = '{$meta_id}' LIMIT 1");
    
    if ($check && $check->num_rows > 0) {
        dbQuery($conn, "UPDATE meta_catalogs SET name = '{$name}', last_synced_at = NOW() WHERE meta_catalog_id = '{$meta_id}'");
    } else {
        dbQuery($conn, "INSERT INTO meta_catalogs (meta_catalog_id, name, last_synced_at) VALUES ('{$meta_id}', '{$name}', NOW())");
    }
}

function updateSearchCache($conn, $product_id, $product_data) {
    $name = dbEscape($conn, $product_data['name'] ?? '');
    $description = dbEscape($conn, $product_data['description'] ?? '');
    $keywords = dbEscape($conn, $name . ' ' . ($product_data['category'] ?? ''));
    
    $search_text = dbEscape($conn, $name . ' ' . $description);
    
    dbQuery($conn, "INSERT INTO meta_product_search_cache (product_id, search_text, keywords) VALUES ({$product_id}, '{$search_text}', '{$keywords}')");
}

// ============ PRODUCT SEARCH FUNCTIONS ============

function searchProducts($conn, $query, $limit = 10) {
    $query = dbEscape($conn, $query);
    $limit = (int)$limit;
    
    $result = dbQuery($conn, "SELECT id, meta_product_id, name, description, price, image_url, status FROM meta_products WHERE status = 'active' AND (name LIKE '%{$query}%' OR description LIKE '%{$query}%') ORDER BY name LIMIT {$limit}");
    
    $products = dbFetchAll($result);
    
    return [
        'success' => true,
        'query' => $query,
        'results' => $products,
        'count' => count($products)
    ];
}

function getProduct($conn, $product_id) {
    $product_id = (int)$product_id;
    
    $result = dbQuery($conn, "SELECT * FROM meta_products WHERE id = {$product_id} LIMIT 1");
    $product = dbFetchOne($result);
    
    if (!$product) {
        return ['success' => false, 'error' => 'Product not found'];
    }
    
    // Get variants
    $variants_result = dbQuery($conn, "SELECT id, variant_sku, variant_name, variant_type, variant_value, price, quantity_in_stock FROM meta_product_variants WHERE product_id = {$product_id} ORDER BY variant_type, variant_value");
    $variants = dbFetchAll($variants_result);
    
    // Get attributes
    $attributes_result = dbQuery($conn, "SELECT attribute_name, attribute_value, attribute_type FROM meta_product_attributes WHERE product_id = {$product_id} ORDER BY attribute_type");
    $attributes = dbFetchAll($attributes_result);
    
    return [
        'success' => true,
        'product' => $product,
        'variants' => $variants,
        'variants_count' => count($variants),
        'attributes' => $attributes
    ];
}

// ============ MAIN EXECUTION ============

if (php_sapi_name() === 'cli') {
    // Command line mode
    $action = $argv[1] ?? '';
    
    if ($action === 'sync') {
        $conn = dbConnect();
        syncAllProducts($conn);
        $conn->close();
    } else {
        echo "Usage: php meta.php sync\n";
    }
} else {
    // Web mode - API
    header('Content-Type: application/json');
    
    $conn = dbConnect();
    
    $action = $_GET['action'] ?? '';
    
    if ($action === 'sync') {
        // Sync products from Meta API
        $token = getenv('META_ACCESS_TOKEN');
        $catalog = getenv('META_CATALOG_ID');
        
        if (!$token || !$catalog) {
            echo json_encode(['success' => false, 'error' => 'META_ACCESS_TOKEN or META_CATALOG_ID not set']);
        } else {
            // Capture output
            ob_start();
            syncAllProducts($conn);
            $sync_output = ob_get_clean();
            
            $count_result = dbQuery($conn, "SELECT COUNT(*) as total FROM meta_products");
            $count = dbFetchOne($count_result);
            
            echo json_encode([
                'success' => true,
                'message' => 'Sync completed',
                'log' => $sync_output,
                'total_products' => $count['total'] ?? 0
            ]);
        }
    } elseif ($action === 'search') {
        $query = $_GET['q'] ?? '';
        $limit = (int)($_GET['limit'] ?? 10);
        
        if (empty($query)) {
            echo json_encode(['success' => false, 'error' => 'Query required']);
        } else {
            echo json_encode(searchProducts($conn, $query, $limit));
        }
    } elseif ($action === 'product') {
        $product_id = (int)($_GET['id'] ?? 0);
        
        if ($product_id === 0) {
            echo json_encode(['success' => false, 'error' => 'Product ID required']);
        } else {
            echo json_encode(getProduct($conn, $product_id));
        }
    } elseif ($action === 'status') {
        $count_result = dbQuery($conn, "SELECT COUNT(*) as total FROM meta_products");
        $count = dbFetchOne($count_result);
        
        echo json_encode([
            'success' => true,
            'status' => 'running',
            'version' => '1.0',
            'total_products' => $count['total'] ?? 0
        ]);
    } else {
        echo json_encode(['success' => false, 'error' => 'Action not found. Use: sync, search, product, status']);
    }
    
    $conn->close();
}
?>
