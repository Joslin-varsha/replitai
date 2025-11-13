"""
Create Product Catalog Excel Template
Generates Excel template with examples for product catalog with attribute pricing
"""

import pandas as pd
from datetime import datetime


def create_product_catalog_template(output_path: str = "Product_Catalog_Template.xlsx"):
    """Create Excel template with all sheets and examples."""
    
    # Create Excel writer
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        
        # ===== SHEET 1: Products =====
        products_data = {
            'Product ID': ['TSHIRT-001', 'JEANS-001', 'SHOES-001'],
            'Title': [
                'Classic Cotton T-Shirt',
                'Slim Fit Denim Jeans',
                'Running Shoes Pro'
            ],
            'Description': [
                'Comfortable 100% cotton t-shirt, perfect for everyday wear. Pre-shrunk fabric.',
                'Stylish slim fit jeans with stretch denim for comfort. 5-pocket design.',
                'Professional running shoes with advanced cushioning and breathable mesh.'
            ],
            'Base Price': [29.99, 79.99, 129.99],
            'Sale Price': [24.99, None, 99.99],
            'Currency': ['USD', 'USD', 'USD'],
            'Category': ['Clothing', 'Clothing', 'Footwear'],
            'Image URL': [
                'https://example.com/tshirt.jpg',
                'https://example.com/jeans.jpg',
                'https://example.com/shoes.jpg'
            ],
            'In Stock': [True, True, True],
            'Stock Quantity': [150, 75, 50],
            
            # Attribute 1: Size
            'Attribute 1 Name': ['Size', 'Size', 'Size'],
            'Attribute 1 Values': ['Small, Medium, Large, XL', 'W28, W30, W32, W34', '7, 8, 9, 10, 11'],
            
            # Attribute 2: Color
            'Attribute 2 Name': ['Color', 'Color', 'Color'],
            'Attribute 2 Values': ['Red, Blue, Black, White', 'Blue, Black', 'Black, White, Blue'],
            
            # Price adjustments for Size attribute
            'Size Small Price': [0, None, None],
            'Size Medium Price': [0, None, None],
            'Size Large Price': [2, None, None],
            'Size XL Price': [5, None, None],
            'Size W28 Price': [None, 0, None],
            'Size W30 Price': [None, 0, None],
            'Size W32 Price': [None, 5, None],
            'Size W34 Price': [None, 10, None],
            'Size 7 Price': [None, None, 0],
            'Size 8 Price': [None, None, 0],
            'Size 9 Price': [None, None, 0],
            'Size 10 Price': [None, None, 5],
            'Size 11 Price': [None, None, 10],
            
            # Price adjustments for Color attribute
            'Color Red Price': [0, None, None],
            'Color Blue Price': [0, 0, 0],
            'Color Black Price': [0, 0, 0],
            'Color White Price': [2, None, 5],
        }
        
        df_products = pd.DataFrame(products_data)
        df_products.to_excel(writer, sheet_name='Products', index=False)
        
        # ===== SHEET 2: Company Info =====
        company_data = {
            'Field': [
                'Company Name',
                'Phone',
                'Email',
                'Address',
                'City',
                'Country',
                'Website',
                'Return Policy',
                'Shipping Info',
                'Business Hours',
                'About Us'
            ],
            'Value': [
                'Awesome Store Inc.',
                '+1-555-0123',
                'support@awesomestore.com',
                '123 Main Street',
                'New York',
                'USA',
                'https://awesomestore.com',
                '30-day money back guarantee. Items must be unused and in original packaging.',
                'Free shipping on orders over $50. Express shipping available for $15.',
                'Monday-Friday: 9 AM - 6 PM EST, Saturday: 10 AM - 4 PM EST',
                'We are a family-owned business providing quality products since 2010. Customer satisfaction is our priority.'
            ]
        }
        
        df_company = pd.DataFrame(company_data)
        df_company.to_excel(writer, sheet_name='Company Info', index=False)
        
        # ===== SHEET 3: FAQs =====
        faq_data = {
            'Question': [
                'Do you ship internationally?',
                'What payment methods do you accept?',
                'How long does shipping take?',
                'Can I return items?',
                'Do you offer gift wrapping?',
                'How do I track my order?',
                'What if my item arrives damaged?',
                'Do you have a physical store?'
            ],
            'Answer': [
                'Yes, we ship to over 50 countries worldwide. International shipping takes 7-14 business days.',
                'We accept Visa, Mastercard, American Express, PayPal, and Apple Pay.',
                'Standard shipping takes 3-5 business days. Express shipping takes 1-2 business days.',
                'Yes, you can return items within 30 days of purchase for a full refund.',
                'Yes, gift wrapping is available for $5 per item at checkout.',
                'You will receive a tracking number via email once your order ships.',
                'Please contact us immediately with photos. We will send a replacement or full refund.',
                'Yes, we have stores in New York, Los Angeles, and Chicago. Visit our website for addresses.'
            ]
        }
        
        df_faq = pd.DataFrame(faq_data)
        df_faq.to_excel(writer, sheet_name='FAQs', index=False)
        
        # ===== SHEET 4: Instructions =====
        instructions_data = {
            'Section': [
                'OVERVIEW',
                'PRODUCTS SHEET',
                'PRODUCTS SHEET',
                'PRODUCTS SHEET',
                'PRODUCTS SHEET',
                'ATTRIBUTE PRICING',
                'ATTRIBUTE PRICING',
                'ATTRIBUTE PRICING',
                'ATTRIBUTE PRICING',
                'COMPANY INFO',
                'FAQS',
                'TIPS'
            ],
            'Instructions': [
                'This template helps you upload your product catalog for the WhatsApp AI chatbot. Fill in all sheets and upload.',
                'Product ID: Unique identifier for each product (e.g., TSHIRT-001)',
                'Title & Description: Clear product name and detailed description',
                'Pricing: Base Price is the starting price. Sale Price is optional for discounts.',
                'Attributes: Add up to 5 attributes (Size, Color, Material, etc.) with comma-separated values',
                'To set different prices for attributes, use columns like "Size Small Price" or "Color Red Price"',
                'Price values are ADJUSTMENTS to base price. Example: Base=29.99, "Size XL Price"=5 means XL costs 34.99',
                'Leave adjustment as 0 or blank if no price change for that attribute value',
                'Example: T-Shirt costs $29.99. Large size adds $2 (=$31.99). XL adds $5 (=$34.99).',
                'Fill in your business details. This info helps the AI answer customer questions.',
                'Add common questions and answers. The AI will use these to help customers.',
                'Save this file and upload it. The system will automatically train the AI on your catalog!'
            ]
        }
        
        df_instructions = pd.DataFrame(instructions_data)
        df_instructions.to_excel(writer, sheet_name='Instructions', index=False)
    
    print(f"✓ Created Excel template: {output_path}")
    print(f"✓ Contains {len(products_data['Product ID'])} example products")
    print(f"✓ Ready to customize and upload!")
    
    return output_path


if __name__ == "__main__":
    import sys
    
    output_file = sys.argv[1] if len(sys.argv) > 1 else "Product_Catalog_Template.xlsx"
    create_product_catalog_template(output_file)
