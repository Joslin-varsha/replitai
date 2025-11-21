<?php
/**
 * Database Connection Handler
 * MySQL connection using PDO
 * 
 * Usage:
 * $db = new DatabaseConnection($host, $database, $user, $password);
 * $result = $db->query("SELECT * FROM meta_products");
 */

class DatabaseConnection {
    private $pdo;
    private $host;
    private $database;
    private $user;
    private $password;
    private $port;
    
    public function __construct($host, $database, $user, $password, $port = 3306) {
        $this->host = $host;
        $this->database = $database;
        $this->user = $user;
        $this->password = $password;
        $this->port = $port;
        
        $this->connect();
    }
    
    /**
     * Connect to database (MySQL)
     */
    private function connect() {
        try {
            $dsn = "mysql:host={$this->host};port={$this->port};dbname={$this->database};charset=utf8mb4";
            $this->pdo = new PDO($dsn, $this->user, $this->password, [
                PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
                PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
                PDO::MYSQL_ATTR_INIT_COMMAND => "SET NAMES utf8mb4"
            ]);
        } catch (Exception $e) {
            die("Database connection failed: " . $e->getMessage());
        }
    }
    
    /**
     * Execute query
     */
    public function query($sql, $params = []) {
        try {
            $stmt = $this->pdo->prepare($sql);
            $stmt->execute($params);
            return $stmt->fetchAll();
        } catch (Exception $e) {
            return ['error' => $e->getMessage()];
        }
    }
    
    /**
     * Execute single row query
     */
    public function queryOne($sql, $params = []) {
        try {
            $stmt = $this->pdo->prepare($sql);
            $stmt->execute($params);
            return $stmt->fetch();
        } catch (Exception $e) {
            return ['error' => $e->getMessage()];
        }
    }
    
    /**
     * Insert record
     */
    public function insert($table, $data) {
        try {
            $columns = implode(', ', array_keys($data));
            $placeholders = implode(', ', array_fill(0, count($data), '?'));
            
            $sql = "INSERT INTO {$table} ({$columns}) VALUES ({$placeholders})";
            $stmt = $this->pdo->prepare($sql);
            $stmt->execute(array_values($data));
            
            return ['success' => true, 'id' => $this->pdo->lastInsertId()];
        } catch (Exception $e) {
            return ['success' => false, 'error' => $e->getMessage()];
        }
    }
    
    /**
     * Update record
     */
    public function update($table, $data, $where) {
        try {
            $set = implode(', ', array_map(fn($k) => "{$k} = ?", array_keys($data)));
            $where_sql = implode(' AND ', array_map(fn($k) => "{$k} = ?", array_keys($where)));
            
            $sql = "UPDATE {$table} SET {$set} WHERE {$where_sql}";
            $stmt = $this->pdo->prepare($sql);
            $stmt->execute(array_merge(array_values($data), array_values($where)));
            
            return ['success' => true];
        } catch (Exception $e) {
            return ['success' => false, 'error' => $e->getMessage()];
        }
    }
    
    /**
     * Delete record
     */
    public function delete($table, $where) {
        try {
            $where_sql = implode(' AND ', array_map(fn($k) => "{$k} = ?", array_keys($where)));
            $sql = "DELETE FROM {$table} WHERE {$where_sql}";
            $stmt = $this->pdo->prepare($sql);
            $stmt->execute(array_values($where));
            
            return ['success' => true];
        } catch (Exception $e) {
            return ['success' => false, 'error' => $e->getMessage()];
        }
    }
    
    /**
     * Get PDO connection for direct access
     */
    public function getConnection() {
        return $this->pdo;
    }
    
    /**
     * Close connection
     */
    public function close() {
        $this->pdo = null;
    }
}
?>
