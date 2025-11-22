"""
AI Agent
LLM interface for OpenAI and Gemini
"""

import os
from typing import Optional, Dict, Any
from dotenv import load_dotenv

load_dotenv()


class OpenAIAgent:
    """OpenAI agent wrapper."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize OpenAI agent."""
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = "gpt-3.5-turbo"
    
    def chat(self, messages: list, **kwargs) -> str:
        """Chat with OpenAI."""
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                **kwargs
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error: {str(e)}"


class GeminiAgent:
    """Gemini agent wrapper."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize Gemini agent."""
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
    
    def chat(self, messages: list, **kwargs) -> str:
        """Chat with Gemini."""
        try:
            from google import genai
            client = genai.Client(api_key=self.api_key)
            
            # Convert to Gemini format
            content = messages[-1].get("content", "") if messages else ""
            
            response = client.models.generate_content(
                model="gemini-pro",
                contents=content,
                **kwargs
            )
            return response.text
        except Exception as e:
            return f"Error: {str(e)}"
