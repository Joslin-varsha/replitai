"""
Excel Product Catalog Parser
Parses product Excel files with attribute-based pricing
Supports Shopify, WooCommerce, and custom platforms
"""

import pandas as pd
import json
from typing import Dict, List, Any, Optional
from datetime import datetime


class ExcelProductParser:
    """Parse product catalog from Excel with attribute pricing."""
    
    def __init__(self, excel_file_path: str):
        """Initialize parser with Excel file path."""
        self.excel_file_path = excel_file_path
        self.products = []
        self.company_info = {}
        self.faqs = []
    
    def parse(self) -> Dict[str, Any]:
        """
        Parse Excel file and return structured data.
        
        Returns:
            Dictionary with products, company_info, and faqs
        """
        # Read all sheets
        excel_data = pd.read_excel(self.excel_file_path, sheet_name=None)
        
        # Parse products sheet
        if 'Products' in excel_data:
            self.products = self._parse_products(excel_data['Products'])
        
        # Parse company info sheet
        if 'Company Info' in excel_data:
            self.company_info = self._parse_company_info(excel_data['Company Info'])
        
        # Parse FAQs sheet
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
        """Parse products sheet with attribute-based pricing."""
        products = []
        
        for _, row in df.iterrows():
            # Skip empty rows
            if pd.isna(row.get('Product ID')):
                continue
            
            # Parse attributes and their pricing
            attributes = self._parse_attributes(row)
            
            product = {
                'id': str(row['Product ID']),
                'title': str(row['Title']),
                'description': str(row.get('Description', '')),
                'base_price': float(row.get('Base Price', 0)),
                'sale_price': float(row.get('Sale Price', 0)) if pd.notna(row.get('Sale Price')) else None,
                'currency': str(row.get('Currency', 'USD')),
                'category': str(row.get('Category', '')),
                'image_url': str(row.get('Image URL', '')),
                'in_stock': bool(row.get('In Stock', True)),
                'stock_quantity': int(row.get('Stock Quantity', 0)) if pd.notna(row.get('Stock Quantity')) else None,
                'attributes': attributes,
                'variants': self._generate_variants(attributes, row)
            }
            
            products.append(product)
        
        return products
    
    def _parse_attributes(self, row: pd.Series) -> Dict[str, List[str]]:
        """
        Parse product attributes from row.
        
        Expected format in Excel:
        - Attribute 1 Name: "Size"
        - Attribute 1 Values: "Small, Medium, Large"
        - Attribute 2 Name: "Color"
        - Attribute 2 Values: "Red, Blue, Green"
        """
        attributes = {}
        
        for i in range(1, 6):  # Support up to 5 attributes
            attr_name_col = f'Attribute {i} Name'
            attr_values_col = f'Attribute {i} Values'
            
            if attr_name_col in row and pd.notna(row.get(attr_name_col)):
                attr_name = str(row[attr_name_col])
                attr_values = str(row.get(attr_values_col, ''))
                
                if attr_values:
                    # Split by comma and clean
                    values = [v.strip() for v in attr_values.split(',') if v.strip()]
                    attributes[attr_name] = values
        
        return attributes
    
    def _generate_variants(self, attributes: Dict[str, List[str]], row: pd.Series) -> List[Dict[str, Any]]:
        """
        Generate product variants based on attributes and pricing.
        
        Pricing logic:
        - Base price from row
        - Attribute-specific price adjustments
        """
        if not attributes:
            # No attributes, single variant
            return [{
                'id': f"{row['Product ID']}-default",
                'name': 'Default',
                'price': float(row.get('Base Price', 0)),
                'sale_price': float(row.get('Sale Price', 0)) if pd.notna(row.get('Sale Price')) else None,
                'attributes': {},
                'in_stock': bool(row.get('In Stock', True))
            }]
        
        # Parse attribute pricing adjustments
        price_adjustments = self._parse_price_adjustments(row)
        
        # Generate all combinations
        variants = []
        variant_combinations = self._generate_combinations(attributes)
        
        for idx, combo in enumerate(variant_combinations):
            # Calculate price with adjustments
            base_price = float(row.get('Base Price', 0))
            adjusted_price = self._calculate_variant_price(base_price, combo, price_adjustments)
            
            variant_id = f"{row['Product ID']}-{idx+1}"
            variant_name = ", ".join([f"{k}: {v}" for k, v in combo.items()])
            
            variants.append({
                'id': variant_id,
                'name': variant_name,
                'price': adjusted_price,
                'sale_price': float(row.get('Sale Price', 0)) if pd.notna(row.get('Sale Price')) else None,
                'attributes': combo,
                'in_stock': bool(row.get('In Stock', True))
            })
        
        return variants
    
    def _parse_price_adjustments(self, row: pd.Series) -> Dict[str, Dict[str, float]]:
        """
        Parse price adjustments for attributes.
        
        Expected format in Excel:
        - Size Small Price: +0
        - Size Medium Price: +5
        - Size Large Price: +10
        - Color Red Price: +0
        - Color Blue Price: +2
        """
        adjustments = {}
        
        # Check all columns for price adjustments
        for col in row.index:
            if 'Price' in col and col not in ['Base Price', 'Sale Price']:
                # Extract attribute name and value
                # Format: "Size Small Price" or "Color Red Price"
                parts = col.replace(' Price', '').split()
                if len(parts) >= 2:
                    attr_name = parts[0]
                    attr_value = ' '.join(parts[1:])
                    
                    if attr_name not in adjustments:
                        adjustments[attr_name] = {}
                    
                    adjustment = float(row.get(col, 0)) if pd.notna(row.get(col)) else 0
                    adjustments[attr_name][attr_value] = adjustment
        
        return adjustments
    
    def _generate_combinations(self, attributes: Dict[str, List[str]]) -> List[Dict[str, str]]:
        """Generate all combinations of attributes."""
        if not attributes:
            return [{}]
        
        import itertools
        
        keys = list(attributes.keys())
        values = list(attributes.values())
        
        combinations = []
        for combo in itertools.product(*values):
            combinations.append(dict(zip(keys, combo)))
        
        return combinations
    
    def _calculate_variant_price(
        self,
        base_price: float,
        attributes: Dict[str, str],
        price_adjustments: Dict[str, Dict[str, float]]
    ) -> float:
        """Calculate final price with attribute adjustments."""
        final_price = base_price
        
        for attr_name, attr_value in attributes.items():
            if attr_name in price_adjustments and attr_value in price_adjustments[attr_name]:
                final_price += price_adjustments[attr_name][attr_value]
        
        return final_price
    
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
                faqs.append({
                    'question': question,
                    'answer': answer
                })
        
        return faqs
    
    def to_json(self, output_path: str):
        """Save parsed data to JSON file."""
        data = self.parse()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        return output_path
    
    def to_text_for_embedding(self) -> str:
        """
        Convert parsed data to text format for RAG embedding.
        
        Returns:
            Formatted text suitable for vector database
        """
        data = self.parse()
        text_parts = []
        
        # Company information
        if data['company_info']:
            text_parts.append("=== COMPANY INFORMATION ===")
            for field, value in data['company_info'].items():
                text_parts.append(f"{field}: {value}")
            text_parts.append("")
        
        # Products
        text_parts.append("=== PRODUCTS ===")
        for product in data['products']:
            text_parts.append(f"\nProduct ID: {product['id']}")
            text_parts.append(f"Title: {product['title']}")
            text_parts.append(f"Description: {product['description']}")
            text_parts.append(f"Base Price: ${product['base_price']}")
            
            if product['sale_price']:
                text_parts.append(f"Sale Price: ${product['sale_price']}")
            
            text_parts.append(f"Category: {product['category']}")
            text_parts.append(f"In Stock: {'Yes' if product['in_stock'] else 'No'}")
            
            # Attributes
            if product['attributes']:
                text_parts.append("Attributes:")
                for attr_name, attr_values in product['attributes'].items():
                    text_parts.append(f"  - {attr_name}: {', '.join(attr_values)}")
            
            # Variants with pricing
            if product['variants']:
                text_parts.append("Available variants:")
                for variant in product['variants']:
                    variant_text = f"  - {variant['name']}: ${variant['price']}"
                    if variant['sale_price']:
                        variant_text += f" (Sale: ${variant['sale_price']})"
                    text_parts.append(variant_text)
        
        # FAQs
        if data['faqs']:
            text_parts.append("\n=== FREQUENTLY ASKED QUESTIONS ===")
            for faq in data['faqs']:
                text_parts.append(f"\nQ: {faq['question']}")
                text_parts.append(f"A: {faq['answer']}")
        
        return "\n".join(text_parts)


def parse_excel_catalog(excel_path: str, output_json_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Convenience function to parse Excel catalog.
    
    Args:
        excel_path: Path to Excel file
        output_json_path: Optional path to save JSON output
    
    Returns:
        Parsed product catalog data
    """
    parser = ExcelProductParser(excel_path)
    data = parser.parse()
    
    if output_json_path:
        parser.to_json(output_json_path)
    
    return data


if __name__ == "__main__":
    # Example usage
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python excel_parser.py <excel_file_path> [output_json_path]")
        sys.exit(1)
    
    excel_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    parser = ExcelProductParser(excel_path)
    
    # Parse and save JSON
    if output_path:
        parser.to_json(output_path)
        print(f"✓ Saved parsed data to {output_path}")
    
    # Print text for embedding
    print("\n=== TEXT FOR EMBEDDING ===")
    print(parser.to_text_for_embedding())
    
    # Print summary
    data = parser.parse()
    print(f"\n✓ Parsed {len(data['products'])} products")
    print(f"✓ Company info fields: {len(data['company_info'])}")
    print(f"✓ FAQs: {len(data['faqs'])}")
