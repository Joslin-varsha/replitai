import os
import pandas as pd
import json


class ExcelProductParser:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.products = []
        self.company_info = []
        self.faqs = []

    def parse(self):
        """Parse the input file (.xlsx or .csv) and extract products."""
        if self.file_path.lower().endswith('.csv'):
            try:
                df = pd.read_csv(self.file_path)
            except Exception as e:
                print(f"Error reading CSV: {e}")
                df = pd.DataFrame()
        else:
            try:
                # Default to Excel
                df = pd.read_excel(self.file_path)
            except Exception as e:
                print(f"Error reading Excel: {e}")
                df = pd.DataFrame()

        # Clean dataframe - replace NaNs
        df = df.fillna("")

        for index, row in df.iterrows():
            product_data = row.to_dict()
            # Try to identify common product fields or just store the raw row
            self.products.append(product_data)

        # For this version, company_info and faqs may remain empty unless specifically handled
        return {
            "products": self.products,
            "company_info": self.company_info,
            "faqs": self.faqs
        }

    def to_json(self, output_path: str):
        """Save parsed data to JSON."""
        data = {
            "products": self.products,
            "company_info": self.company_info,
            "faqs": self.faqs
        }
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)

    def to_text_for_embedding(self) -> str:
        """Convert parsed data into text chunks suitable for embedding."""
        text_chunks = []
        for p in self.products:
            # Build string representing product
            lines = []
            for k, v in p.items():
                if str(v).strip():
                    lines.append(f"{str(k).title()}: {str(v)}")
            product_text = "\n".join(lines)
            text_chunks.append("Product Details:\n" + product_text)
            
        return "\n\n".join(text_chunks)
