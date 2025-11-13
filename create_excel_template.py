"""
Create Simple Product Catalog Template - Shopify Style
Each row = one variant with its own price
"""

import pandas as pd


def create_product_catalog_template(output_path: str = "Product_Catalog_Template.xlsx"):
    """Create simple Excel template - Shopify style."""
    
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        
        # PRODUCTS SHEET - Each row is one variant
        products_data = {
            'Product ID': ['TSHIRT-001', 'TSHIRT-001', 'TSHIRT-001', 'JEANS-001', 'JEANS-001', 'SHOES-001'],
            'Title': ['Classic T-Shirt', 'Classic T-Shirt', 'Classic T-Shirt', 'Slim Fit Jeans', 'Slim Fit Jeans', 'Running Shoes'],
            'Variant': ['Small / Red', 'Medium / Blue', 'Large / White', 'W30 / Blue', 'W32 / Black', 'Size 9 / Black'],
            'Price': [29.99, 29.99, 34.99, 79.99, 84.99, 129.99],
            'Sale Price': [24.99, None, None, None, None, 99.99],
            'Description': [
                'Comfortable 100% cotton t-shirt',
                'Comfortable 100% cotton t-shirt',
                'Comfortable 100% cotton t-shirt',
                'Stylish slim fit jeans',
                'Stylish slim fit jeans',
                'Professional running shoes'
            ],
            'Category': ['Clothing', 'Clothing', 'Clothing', 'Clothing', 'Clothing', 'Footwear'],
            'SKU': ['TS-SM-RD', 'TS-MD-BL', 'TS-LG-WH', 'JN-30-BL', 'JN-32-BK', 'SH-9-BK'],
            'Image URL': [
                'https://example.com/tshirt.jpg',
                'https://example.com/tshirt.jpg',
                'https://example.com/tshirt.jpg',
                'https://example.com/jeans.jpg',
                'https://example.com/jeans.jpg',
                'https://example.com/shoes.jpg'
            ],
            'In Stock': [True, True, True, True, True, True],
            'Stock': [50, 40, 30, 20, 15, 25]
        }
        
        df_products = pd.DataFrame(products_data)
        df_products.to_excel(writer, sheet_name='Products', index=False)
        
        # COMPANY INFO SHEET
        company_data = {
            'Field': ['Company Name', 'Phone', 'Email', 'Address', 'Website', 'Return Policy', 'Shipping Info'],
            'Value': [
                'Awesome Store',
                '+1-555-0123',
                'support@store.com',
                '123 Main St, New York',
                'https://store.com',
                '30-day returns, full refund',
                'Free shipping over $50'
            ]
        }
        df_company = pd.DataFrame(company_data)
        df_company.to_excel(writer, sheet_name='Company Info', index=False)
        
        # FAQS SHEET
        faq_data = {
            'Question': [
                'Do you ship internationally?',
                'What payment methods do you accept?',
                'How long does shipping take?'
            ],
            'Answer': [
                'Yes, we ship worldwide. International shipping takes 7-14 days.',
                'We accept Visa, Mastercard, PayPal, and Apple Pay.',
                'Standard shipping: 3-5 days. Express: 1-2 days.'
            ]
        }
        df_faq = pd.DataFrame(faq_data)
        df_faq.to_excel(writer, sheet_name='FAQs', index=False)
        
        # INSTRUCTIONS SHEET
        instructions_data = {
            'Column': ['Product ID', 'Title', 'Variant', 'Price', 'Sale Price', 'Description', 'Category', 'SKU', 'In Stock', 'Stock'],
            'Instructions': [
                'Unique ID for the product (same for all variants)',
                'Product name (same for all variants)',
                'Variant description (e.g., "Small / Red" or "Default")',
                'Regular price for this variant',
                'Sale price (leave blank if no sale)',
                'Product description',
                'Product category',
                'Stock keeping unit (unique per variant)',
                'TRUE or FALSE',
                'Number of units in stock'
            ]
        }
        df_instructions = pd.DataFrame(instructions_data)
        df_instructions.to_excel(writer, sheet_name='Instructions', index=False)
    
    print(f"✓ Created: {output_path}")
    return output_path


if __name__ == "__main__":
    import sys
    output_file = sys.argv[1] if len(sys.argv) > 1 else "Product_Catalog_Template.xlsx"
    create_product_catalog_template(output_file)
