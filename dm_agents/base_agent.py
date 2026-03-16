import json
from typing import List, Dict, Any

class BaseAgent:
    """
    Base class for all DM agents.
    
    This class provides common functionality like LLM interaction,
    JSON parsing, and message handling.
    """
    
    def __init__(self, name: str, system_prompt: str, 
                 llm_url: str = "http://192.168.0.222:1234/v1/chat/completions",
                 model: str = "qwen2.5-coder-7b-instruct"):
        self.name = name
        self.system_prompt = system_prompt
        self.llm_url = llm_url
        self.model = model
        
    def call_llm(self, messages: List[Dict[str, Any]]) -> str:
        """
        Sends a request to the LM Studio API.
        
        Args:
            messages: List of message dictionaries for the LLM
            
        Returns:
            The response text from the LLM
        """
        try:
            import requests
            headers = {
                "Content-Type": "application/json"
            }
            
            data = {
                "model": self.model,
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 1000
            }
            
            response = requests.post(self.llm_url, json=data, headers=headers)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"Error calling LLM: {str(e)}")
            return f"Error communicating with LLM: {str(e)}"
    
    def generate(self, user_message: str) -> str:
        """
        Convenience method to generate a response by appending system prompt.
        
        Args:
            user_message: The message from the user
            
        Returns:
            Generated response
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_message}
        ]
        return self.call_llm(messages)
    
    def generate_json(self, user_message: str) -> Dict[str, Any]:
        """
        Generates a JSON response from the LLM.
        
        Args:
            user_message: The message to send to the LLM
            
        Returns:
            Parsed JSON response as dictionary
        """
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_message}
        ]
        response_text = self.call_llm(messages)
        
        try:
            return json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"Failed to parse JSON: {str(e)}")
            return {"error": f"Invalid JSON response from LLM: {response_text}"}
    
    def _get_system_message(self) -> str:
        """Returns the system prompt for this agent."""
        return self.system_prompt

# Add docstrings and type hints as needed
base_agent = BaseAgent("Base Agent", "You are a base agent for DM systems.")