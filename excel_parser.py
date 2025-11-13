"""
Simple Excel Product Catalog Parser - Shopify Style
Each row = one variant with its own price (like Shopify CSV)
"""

import pandas as pd
import json
from typing import Dict, List, Any, Optional
from datetime import datetime


class ExcelProductParser:
    """Parse product catalog from Excel - simple Shopify-style format."""
    
    def __init__(self, excel_file_path: str):
        self.excel_file_path = excel_file_path
        self.products = []
        self.company_info = {}
        self.faqs = []
    
    def parse(self) -> Dict[str, Any]:
        """Parse Excel file and return structured data."""
        excel_data = pd.read_excel(self.excel_file_path, sheet_name=None)
        
        if 'Products' in excel_data:
            self.products = self._parse_products(excel_data['Products'])
        
        if 'Company Info' in excel_data:
            self.company_info = self._parse_company_info(excel_data['Company Info'])
        
        if 'FAQs' in excel_data:
            self.faqs = self._parse_faqs(excel_data['FAQs'])
        
        return {
            'products': self.products,
            'company_info': self.company_info,
            'faqs': self.faqs,
            'metadata': {
                'source': 'excel',
                'file_path': self.excel_file_path,
                'parsed_at': datetime.now().isoformat(),
                'total_products': len(self.products)
            }
        }
    
    def _parse_products(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Parse products - each row is one variant."""
        products = []
        
        for _, row in df.iterrows():
            if pd.isna(row.get('Product ID')):
                continue
            
            product = {
                'id': str(row['Product ID']),
                'title': str(row['Title']),
                'variant': str(row.get('Variant', 'Default')),
                'price': float(row.get('Price', 0)),
                'sale_price': float(row.get('Sale Price', 0)) if pd.notna(row.get('Sale Price')) else None,
                'description': str(row.get('Description', '')),
                'category': str(row.get('Category', '')),
                'sku': str(row.get('SKU', '')),
                'image_url': str(row.get('Image URL', '')),
                'in_stock': bool(row.get('In Stock', True)),
                'stock_quantity': int(row.get('Stock', 0)) if pd.notna(row.get('Stock')) else None,
            }
            
            products.append(product)
        
        return products
    
    def _parse_company_info(self, df: pd.DataFrame) -> Dict[str, str]:
        """Parse company information sheet."""
        company_info = {}
        for _, row in df.iterrows():
            field = str(row.get('Field', ''))
            value = str(row.get('Value', ''))
            if field and value:
                company_info[field] = value
        return company_info
    
    def _parse_faqs(self, df: pd.DataFrame) -> List[Dict[str, str]]:
        """Parse FAQs sheet."""
        faqs = []
        for _, row in df.iterrows():
            question = str(row.get('Question', ''))
            answer = str(row.get('Answer', ''))
            if question and answer:
                faqs.append({'question': question, 'answer': answer})
        return faqs
    
    def to_json(self, output_path: str):
        """Save parsed data to JSON file."""
        data = self.parse()
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return output_path
    
    def to_text_for_embedding(self) -> str:
        """Convert to text format for RAG embedding."""
        data = self.parse()
        text_parts = []
        
        if data['company_info']:
            text_parts.append("=== COMPANY INFORMATION ===")
            for field, value in data['company_info'].items():
                text_parts.append(f"{field}: {value}")
            text_parts.append("")
        
        text_parts.append("=== PRODUCTS ===")
        for product in data['products']:
            text_parts.append(f"\nProduct: {product['title']} - {product['variant']}")
            text_parts.append(f"Price: ${product['price']}")
            if product['sale_price']:
                text_parts.append(f"Sale Price: ${product['sale_price']}")
            text_parts.append(f"Description: {product['description']}")
            text_parts.append(f"Category: {product['category']}")
            text_parts.append(f"SKU: {product['sku']}")
            text_parts.append(f"In Stock: {'Yes' if product['in_stock'] else 'No'}")
            if product['stock_quantity']:
                text_parts.append(f"Stock: {product['stock_quantity']} units")
        
        if data['faqs']:
            text_parts.append("\n=== FREQUENTLY ASKED QUESTIONS ===")
            for faq in data['faqs']:
                text_parts.append(f"\nQ: {faq['question']}")
                text_parts.append(f"A: {faq['answer']}")
        
        return "\n".join(text_parts)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python excel_parser.py <excel_file>")
        sys.exit(1)
    
    parser = ExcelProductParser(sys.argv[1])
    print(parser.to_text_for_embedding())
