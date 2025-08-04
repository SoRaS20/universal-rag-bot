import os
import asyncio
from typing import Optional
import google.generativeai as genai
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import HumanMessage, SystemMessage

class LLMService:
    def __init__(self):
        # Configure Google Generative AI
        genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
        
        # Initialize the model
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
        
        # Initialize LangChain wrapper for more advanced features
        self.langchain_model = ChatGoogleGenerativeAI(
            model="gemini-pro",
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0.7,
            max_output_tokens=2048
        )
        
        # System prompt for RAG
        self.system_prompt = """You are a helpful AI assistant that answers questions based on provided context. 
        Your role is to:
        1. Analyze the given context carefully
        2. Answer questions accurately based on the context
        3. If the context doesn't contain enough information, say so clearly
        4. Provide clear, concise, and helpful responses
        5. Cite specific parts of the context when relevant
        
        Always be honest about what you know and don't know based on the provided context."""
    
    async def generate_answer(self, question: str, context: str) -> str:
        """
        Generate an answer using Gemini based on the question and context
        """
        try:
            # Create the prompt
            prompt = f"""
            {self.system_prompt}
            
            Context:
            {context}
            
            Question: {question}
            
            Please provide a clear and accurate answer based on the context above. If the context doesn't contain enough information to answer the question, please say so.
            """
            
            # Generate response using Gemini
            response = await asyncio.to_thread(
                self.model.generate_content,
                prompt
            )
            
            return response.text
            
        except Exception as e:
            return f"Error generating answer: {str(e)}"
    
    async def generate_answer_with_langchain(self, question: str, context: str) -> str:
        """
        Generate an answer using LangChain wrapper for more advanced features
        """
        try:
            # Create messages
            messages = [
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=f"""
                Context:
                {context}
                
                Question: {question}
                
                Please provide a clear and accurate answer based on the context above.
                """)
            ]
            
            # Generate response
            response = await self.langchain_model.agenerate([messages])
            
            return response.generations[0][0].text
            
        except Exception as e:
            return f"Error generating answer: {str(e)}"
    
    async def generate_multimodal_answer(self, question: str, context: str, image_base64: Optional[str] = None) -> str:
        """
        Generate an answer that can handle both text and image inputs
        """
        try:
            if image_base64:
                # Use multimodal model for image + text
                multimodal_model = genai.GenerativeModel('gemini-pro-vision')
                
                # Decode base64 image
                import base64
                import io
                from PIL import Image
                
                image_data = base64.b64decode(image_base64)
                image = Image.open(io.BytesIO(image_data))
                
                # Create multimodal prompt
                prompt = f"""
                {self.system_prompt}
                
                Text Context:
                {context}
                
                Question: {question}
                
                Please analyze both the image and the text context to answer the question.
                """
                
                # Generate response with image
                response = await asyncio.to_thread(
                    multimodal_model.generate_content,
                    [prompt, image]
                )
                
                return response.text
            else:
                # Use text-only model
                return await self.generate_answer(question, context)
                
        except Exception as e:
            return f"Error generating multimodal answer: {str(e)}"
    
    async def generate_structured_answer(self, question: str, context: str) -> dict:
        """
        Generate a structured answer with confidence and reasoning
        """
        try:
            prompt = f"""
            {self.system_prompt}
            
            Context:
            {context}
            
            Question: {question}
            
            Please provide a structured response with:
            1. Answer: The main answer to the question
            2. Confidence: High/Medium/Low based on how well the context supports the answer
            3. Reasoning: Brief explanation of how you arrived at the answer
            4. Sources: Key information from the context that supports your answer
            """
            
            response = await asyncio.to_thread(
                self.model.generate_content,
                prompt
            )
            
            return {
                "answer": response.text,
                "raw_response": response.text
            }
            
        except Exception as e:
            return {
                "answer": f"Error generating answer: {str(e)}",
                "raw_response": ""
            } 