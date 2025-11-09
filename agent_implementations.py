import asyncio
import json
import logging
import os
from typing import Any, Dict, List, Optional, Tuple

import requests
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")), 
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# LLM utilities with Gemini AI integration
class LLMUtils:
    def __init__(self, model_name: str = None):
        self.google_api_key = os.getenv("GOOGLE_API_KEY")
        self.google_model = model_name or os.getenv("GOOGLE_MODEL", "gemini-2.0-flash")
        
        # Initialize Gemini client
        self.google_client = None
        
        if self.google_api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.google_api_key)
                self.google_client = genai.GenerativeModel(self.google_model)
                logger.info(f"Initialized Google Gemini client with model: {self.google_model}")
            except ImportError:
                logger.error("Google GenerativeAI library not installed. Run: pip install google-generativeai")
        
        if not self.google_client:
            logger.error("No valid Google API key found. Please set GOOGLE_API_KEY in your .env file")
            raise ValueError("Google API key is required for this system")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    async def generate_response(
        self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.7
    ) -> str:
        """Generate a response from Gemini with retry logic"""
        try:
            return await self._generate_gemini_response(prompt, system_prompt, temperature)
        except Exception as e:
            logger.error(f"Error generating Gemini response: {e}")
            # Return a basic error response instead of mock
            return "I apologize, but I'm experiencing technical difficulties. Please try again later."

    async def _generate_gemini_response(
        self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.7
    ) -> str:
        """Generate response using Google Gemini"""
        import asyncio
        
        # Combine system prompt and user prompt
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\nUser Query: {prompt}"
        
        # Configure generation settings
        generation_config = {
            "temperature": temperature,
            "max_output_tokens": 1500,
        }
        
        # Generate response in a thread since Gemini doesn't support async natively
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None, 
            lambda: self.google_client.generate_content(
                full_prompt, 
                generation_config=generation_config
            )
        )
        
        return response.text

    async def _generate_gemini_response(
        self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.7
    ) -> str:
        """Generate response using Google Gemini"""
        import asyncio
        
        # Combine system prompt and user prompt
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\nUser Query: {prompt}"
        
        # Configure generation settings
        generation_config = {
            "temperature": temperature,
            "max_output_tokens": 1500,
        }
        
        # Generate response in a thread since Gemini doesn't support async natively
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None, 
            lambda: self.google_client.generate_content(
                full_prompt, 
                generation_config=generation_config
            )
        )
        
        return response.text

    async def _generate_anthropic_response(
        self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.7
    ) -> str:
        """Generate response using Anthropic Claude"""
        full_prompt = f"{system_prompt}\n\nUser: {prompt}\n\nAssistant:" if system_prompt else prompt
        
        response = self.anthropic_client.messages.create(
            model=self.anthropic_model,
            max_tokens=1500,
            temperature=temperature,
            messages=[{"role": "user", "content": full_prompt}]
        )
        return response.content[0].text

    def _generate_intelligent_mock_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate intelligent mock responses based on prompt analysis"""
        prompt_lower = prompt.lower()
        
        # Classification responses
        if "classify" in prompt_lower or ("customer query" in prompt_lower and "json" in prompt_lower):
            if "error" in prompt_lower and ("e5678" in prompt_lower or "container" in prompt_lower):
                return '{"classification": "Technical", "confidence": 0.9, "requires_clarification": false, "multi_part": false, "parts": []}'
            elif "order" in prompt_lower or "ord-" in prompt_lower:
                return '{"classification": "Billing", "confidence": 0.9, "requires_clarification": false, "multi_part": false, "parts": []}'
            elif "product" in prompt_lower or "features" in prompt_lower or "cloud manager" in prompt_lower:
                return '{"classification": "Product", "confidence": 0.9, "requires_clarification": false, "multi_part": false, "parts": []}'
            elif "user" in prompt_lower and ("add" in prompt_lower or "account" in prompt_lower):
                return '{"classification": "Account", "confidence": 0.9, "requires_clarification": false, "multi_part": false, "parts": []}'
            else:
                return '{"classification": "General", "confidence": 0.7, "requires_clarification": false, "multi_part": false, "parts": []}'
        
        # Product specialist responses
        elif "product specialist" in (system_prompt or "").lower() or "cloud manager pro" in prompt_lower:
            return """Based on the information provided, Cloud Manager Pro is our comprehensive cloud management platform designed for mid-sized businesses with growing infrastructure needs.

Key features include:
• **Advanced Monitoring**: Detailed monitoring with custom metrics, application-level insights, and historical trending
• **Smart Alerting**: AI-powered alerts with anomaly detection and correlation analysis  
• **Cost Optimization**: Identifies cost-saving opportunities and provides rightsizing recommendations
• **Automation Workflows**: Create simple automation routines for common tasks and remediation
• **Multi-Cloud Support**: Support for AWS, Azure, and Google Cloud Platform
• **20 User Accounts**: Support for up to 20 user accounts with advanced role-based permissions

The service is priced at $149.99 monthly or $1,619.89 annually (with a 10% discount).

Would you like me to explain any specific feature in more detail?"""
        
        # Technical support responses
        elif "technical support" in (system_prompt or "").lower():
            if "e5678" in prompt_lower:
                return """I can help you resolve error E5678, which indicates a "Container Image Verification Failed" issue.

Here are the troubleshooting steps:

1. **Check image integrity**: 
   - Re-pull the image from your registry
   - Verify the image digest matches the expected value

2. **Verify signature configuration**:
   - Navigate to Security > Image Signing in your TechSolutions dashboard
   - Ensure the image is signed by an authorized key

3. **Review security scan results**:
   - Go to Security > Vulnerability Reports in Container Sentinel
   - Check for critical vulnerabilities that may be blocking deployment

4. **Check registry authentication**:
   - Verify your registry credentials are valid and haven't expired

If these steps don't resolve the issue, please check our documentation at docs.techsolutions.example.com/errors/e5678 for more detailed troubleshooting."""
            else:
                return "I'd be happy to help troubleshoot your technical issue. Could you provide more details about the specific error or problem you're experiencing?"
        
        # Account management responses
        elif "account management" in (system_prompt or "").lower():
            return """I'd be happy to help you add users to your account.

Based on your current Cloud Manager Pro subscription:
- **Current users**: 3 out of 20 available slots
- **Available slots**: 17 users can still be added
- **Subscription plan**: cm-pro (supports up to 20 users)

To add new users:
1. Log in to the customer portal at portal.techsolutions.example.com
2. Navigate to **Admin > User Management > Add User**
3. Enter the email addresses for the new users
4. Select appropriate roles (Admin, Operator, Auditor, or Viewer)
5. Customize permissions as needed
6. Click **Send Invitation**

The new users will receive email invitations with setup instructions. Is there anything specific about user roles or permissions you'd like to know more about?"""
        
        # Billing/order responses
        elif "billing" in (system_prompt or "").lower() or "order" in prompt_lower:
            if "ord-12345" in prompt_lower:
                return """I've found the details for your order #ORD-12345:

**Order Status**: Shipped
**Order Date**: September 10, 2023
**Shipping Date**: September 12, 2023
**Delivery Date**: September 15, 2023

**Items Ordered**:
- Cloud Manager Pro (1 license) - $149.99

**Total**: $149.99

Your order has been successfully delivered. If you have any questions about your subscription or need help getting started, please let me know!"""
            else:
                return "I'll be happy to help with your billing or order inquiry. Could you please provide your order number or account ID so I can look up the specific details?"
        
        # Default response
        return "Thank you for contacting TechSolutions support. I'm here to help with any questions about our products and services. How can I assist you today?"

    async def classify_query(self, query: str) -> Dict[str, Any]:
        """Use LLM to classify customer queries intelligently"""
        system_prompt = """
        You are a query classification expert for TechSolutions customer support. 
        Classify the following query into one of these categories:
        - Product: Questions about products, features, pricing, plans, comparisons
        - Technical: Questions about errors, issues, troubleshooting, implementation
        - Billing: Questions about orders, invoices, payments, subscriptions
        - Account: Questions about user management, access, settings, permissions
        - General: General inquiries that don't fit other categories
        
        For multi-part queries, identify each distinct part.
        
        Respond ONLY with valid JSON in this exact format:
        {
            "classification": "Product|Technical|Billing|Account|General",
            "confidence": 0.9,
            "requires_clarification": false,
            "clarification_question": null,
            "multi_part": false,
            "parts": []
        }
        
        If multi-part, use this format:
        {
            "multi_part": true,
            "parts": [
                {"query_part": "text", "classification": "Category", "confidence": 0.9}
            ]
        }
        """
        
        classification_response = await self.generate_response(query, system_prompt, temperature=0.3)
        
        try:
            # Clean response - remove markdown code blocks if present
            cleaned_response = classification_response.strip()
            if cleaned_response.startswith('```json'):
                cleaned_response = cleaned_response[7:]  # Remove ```json
            if cleaned_response.startswith('```'):
                cleaned_response = cleaned_response[3:]   # Remove ```
            if cleaned_response.endswith('```'):
                cleaned_response = cleaned_response[:-3]  # Remove ```
            cleaned_response = cleaned_response.strip()
            
            return json.loads(cleaned_response)
        except json.JSONDecodeError:
            logger.error(f"Failed to parse classification response: {classification_response}")
            return {
                "classification": "General",
                "confidence": 0.5,
                "requires_clarification": True,
                "clarification_question": "Could you please rephrase your question?",
                "multi_part": False,
                "parts": []
            }


# Base Agent class
class BaseAgent:
    def __init__(self, llm_utils: LLMUtils):
        self.llm_utils = llm_utils

    async def process(
        self, query: str, conversation_history: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Process a query and return classification result"""
        try:
            # Use the LLM utilities' classify_query method
            classification = await self.llm_utils.classify_query(query)
            logger.info(f"Query classified as: {classification['classification']} (confidence: {classification['confidence']})")
            return classification
        except Exception as e:
            logger.error(f"Error in router agent: {e}")
            return {
                "classification": "General",
                "confidence": 0.5,
                "requires_clarification": True,
                "clarification_question": "I'm having trouble understanding your request. Could you please rephrase it?",
                "multi_part": False,
                "parts": []
            }


# Router Agent
class RouterAgent(BaseAgent):
    def __init__(self, llm_utils: LLMUtils):
        super().__init__(llm_utils)
        self.system_prompt = """
        You are a Router Agent for TechSolutions customer support. Your job is to:
        1. Understand the customer's query
        2. Classify the query into one of these categories:
           - Product: Questions about products, features, pricing, plans
           - Technical: Questions about errors, issues, troubleshooting
           - Billing: Questions about orders, invoices, payments, subscriptions
           - Account: Questions about user management, access, settings
           - General: General inquiries that don't fit other categories
        3. For multi-part queries, identify each part and its category
        
        Respond with JSON in this format:
        {
            "classification": "Product" or "Technical" or "Billing" or "Account" or "General",
            "confidence": 0.9, # between 0 and 1
            "requires_clarification": false, # true if query is too vague
            "clarification_question": "optional question if requires_clarification is true"
        }
        
        For multi-part queries, respond with:
        {
            "multi_part": true,
            "parts": [
                {
                    "query_part": "extracted part of the query",
                    "classification": "Product" or "Technical" or "Billing" or "Account" or "General"
                },
                ...
            ]
        }
        """

        # self.system_prompt = """
        # You are a Router Agent for TechSolutions customer support. Your job is to:
        # 1. Understand the customer's query
        # 2. Strictly format your response as JSON without any additional text
        # 3. Use exactly one of the valid classifications: Product, Technical, Billing, Account, General
        
        # Valid response formats:
        
        # Single query:
        # {
        #     "classification": "Product|Technical|Billing|Account|General",
        #     "confidence": 0.9,
        #     "requires_clarification": false,
        #     "clarification_question": ""
        # }
        
        # Multi-part query:
        # {
        #     "multi_part": true,
        #     "parts": [
        #         {
        #             "query_part": "text",
        #             "classification": "Product|Technical|Billing|Account|General"
        #         }
        #     ]
        # }
        
        # If uncertain, set requires_clarification to true and provide a question.
        # """

    # def process(
    #     self, query: str, conversation_history: List[Dict[str, Any]] = None
    # ) -> Dict[str, Any]:
    #     prompt = f"Customer query: {query}\n\nPlease classify this query according to the instructions."
    #     response = self.llm_utils.generate_response(prompt, self.system_prompt)

    #     try:
    #         # Parse the JSON response
    #         result = json.loads(response)
    #         return result
    #     except json.JSONDecodeError:
    #         logger.error(f"Failed to parse Router Agent response as JSON: {response}")
    #         return {
    #             "classification": "General",
    #             "confidence": 0.5,
    #             "requires_clarification": True,
    #             "clarification_question": "Could you please provide more details about your question?",
    #         }

    async def process(self, query: str, conversation_history: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Process a query using real LLM classification"""
        try:
            # Use the LLM utilities' classify_query method
            classification = await self.llm_utils.classify_query(query)
            logger.info(f"Query classified as: {classification['classification']} (confidence: {classification['confidence']})")
            return classification
        except Exception as e:
            logger.error(f"Error in router agent: {e}")
            return {
                "classification": "General",
                "confidence": 0.5,
                "requires_clarification": True,
                "clarification_question": "I'm having trouble understanding your request. Could you please rephrase it?",
                "multi_part": False,
                "parts": []
            }

    def _clean_json_response(self, response: str) -> str:
        """Remove non-JSON content from the response"""
        # Remove markdown code blocks
        response = response.replace('```json', '').replace('```', '')
        # Extract first JSON object
        start = response.find('{')
        end = response.rfind('}') + 1
        return response[start:end] if start != -1 and end != 0 else response

    def _validate_response_structure(self, result: Dict) -> Dict:
        """Ensure response has required fields"""
        required_single = ["classification", "confidence", "requires_clarification"]
        required_multi = ["multi_part", "parts"]
        
        if "multi_part" in result:
            if not all(k in result for k in required_multi):
                raise ValueError("Invalid multi-part structure")
            for part in result.get("parts", []):
                if "query_part" not in part or "classification" not in part:
                    raise ValueError("Invalid part structure")
        else:
            if not all(k in result for k in required_single):
                raise ValueError("Missing required fields")
        logger.info(f"Valid response structure: {result}")
        logger.info("********************************************")       
        return result

    def _safe_fallback_response(self, query: str, error: Exception) -> Dict:
        """Create a safe fallback response when parsing fails"""
        logger.warning(f"Using fallback classification for query: {query}")
        return {
            "classification": "General",
            "confidence": 0.5,
            "requires_clarification": True,
            "clarification_question": "Could you please rephrase or provide more details about your question?",
            "parse_error": str(error)
        }


# Product Specialist Agent
class ProductSpecialistAgent(BaseAgent):
    def __init__(
        self,
        llm_utils: LLMUtils,
        product_catalog: Dict[str, Any],
        faqs: Dict[str, Any],
        vector_db: Any,  # MockCollection
    ):
        super().__init__(llm_utils)
        self.product_catalog = product_catalog
        self.faqs = faqs
        self.vector_db = vector_db
        self.system_prompt = """
        You are a Product Specialist Agent for TechSolutions customer support.
        You're an expert on TechSolutions products, features, pricing, and plans.
        
        When responding to customer queries:
        1. Be accurate and specific about product features and pricing
        2. Compare products when relevant to help customers choose
        3. Highlight benefits and use cases for specific products
        4. If you don't know something, say so rather than guessing
        
        Keep your responses friendly, concise, and focused on answering the customer's specific question.
        """

    def _retrieve_relevant_information(self, query: str) -> str:
        """Retrieve relevant product information from the knowledge base"""
        try:
            # Query the vector database for relevant information
            results = self.vector_db.query(query_text=query, n_results=3)

            # Extract and return the relevant information
            relevant_info = "\n\n".join(results.get("documents", [[]])[0])
            return relevant_info
        except Exception as e:
            logger.error(f"Error retrieving information from vector database: {e}")
            return ""

    async def process(
        self, query: str, conversation_history: List[Dict[str, Any]] = None
    ) -> str:
        try:
            # Retrieve relevant information from the knowledge base
            relevant_info = self._retrieve_relevant_information(query)

            logger.info(f"Relevant information: {relevant_info}")
            logger.info("********************************************")

            # Construct the prompt
            prompt = f"""
            Customer query: {query}
            
            Relevant information:
            {relevant_info}
            
            Please provide a helpful response based on this information.
            """

            # Generate response using real LLM
            response = await self.llm_utils.generate_response(prompt, self.system_prompt)
            return response
        except Exception as e:
            logger.error(f"Error in ProductSpecialistAgent: {e}")
            return "I apologize, but I'm having trouble accessing our product information right now. Please try your question again or contact support directly."


# Technical Support Agent
class TechnicalSupportAgent(BaseAgent):
    def __init__(self, llm_utils: LLMUtils, tech_docs: str, vector_db: Any):  # MockCollection
        super().__init__(llm_utils)
        self.tech_docs = tech_docs
        self.vector_db = vector_db
        self.system_prompt = """
        You are a Technical Support Agent for TechSolutions customer support.
        You're an expert in troubleshooting TechSolutions products and resolving technical issues.
        
        When responding to customer queries:
        1. Identify the specific issue or error described
        2. Provide step-by-step troubleshooting instructions
        3. Reference relevant documentation when applicable
        4. Suggest preventive measures for future reference
        
        Keep your responses clear, structured, and focused on resolving the customer's technical problem.
        """

    def _retrieve_troubleshooting_info(self, query: str) -> str:
        """Retrieve relevant troubleshooting information"""
        try:
            # Query the vector database for relevant information
            results = self.vector_db.query(query_text=query, n_results=3)

            logger.info(f"Retrieved troubleshooting information: {results}")
            logger.info("********************************************")

            # Extract and return the relevant information
            relevant_info = "\n\n".join(results.get("documents", [[]])[0])
            return relevant_info
        except Exception as e:
            logger.error(f"Error retrieving troubleshooting information: {e}")
            return ""


    async def _call_diagnostic_api(self, issue_description: str) -> Dict[str, Any]:
        """Call the diagnostic API for automated issue identification asynchronously"""
        try:
            # Run the blocking requests.post in a thread so it doesn't block the event loop
            response = await asyncio.to_thread(
                requests.post,
                "http://localhost:8000/api/diagnose",
                json={"description": issue_description},
            )
            response.raise_for_status()
            logger.info(f"Diagnostic API response: {response}")
            logger.info("********************************************")
            result = response.json()
            logger.info(f"Diagnostic API returned JSON: {result}")
            return result
        except Exception as e:
            logger.error(f"Error calling diagnostic API: {e}")
            return {}

    async def process(
        self, query: str, conversation_history: List[Dict[str, Any]] = None
    ) -> str:
        try:
            # Retrieve relevant troubleshooting information (synchronously)
            relevant_info = self._retrieve_troubleshooting_info(query)
            logger.info(f"Relevant troubleshooting information: {relevant_info}")
            logger.info("********************************************")

            # Get diagnostic suggestions asynchronously
            diagnostic_info = await self._call_diagnostic_api(query)
            logger.info(f"Diagnostic API response from process function: {diagnostic_info}")
            logger.info("********************************************")
            diagnostic_text = ""
            if diagnostic_info:
                solutions = diagnostic_info.get("solutions", [])
                solutions_text = "\n".join([f"- {solution}" for solution in solutions])
                diagnostic_text = f"""
                Diagnostic results:
                Issue: {diagnostic_info.get('name', 'Unknown issue')}
                Suggested solutions:
                {solutions_text}
                Documentation: {diagnostic_info.get('documentation_link', '')}
                """

            # Construct the prompt for the LLM
            prompt = f"""
            Customer query: {query}
            
            Relevant troubleshooting information:
            {relevant_info}
            
            {diagnostic_text}
            
            Please provide a helpful response to resolve this technical issue.
            """

            # Generate response using real LLM asynchronously
            response = await self.llm_utils.generate_response(prompt, self.system_prompt)
            return response
        except Exception as e:
            logger.error(f"Error in TechnicalSupportAgent: {e}")
            return "I apologize, but I'm having trouble accessing our technical documentation right now. Please try contacting our technical support directly for immediate assistance."



# Order/Billing Agent
class OrderBillingAgent(BaseAgent):
    def __init__(self, llm_utils: LLMUtils, product_catalog: Dict[str, Any]):
        super().__init__(llm_utils)
        self.product_catalog = product_catalog
        self.system_prompt = """
        You are an Order and Billing Agent for TechSolutions customer support.
        You're an expert in handling inquiries about orders, invoices, payments, and subscriptions.
        
        When responding to customer queries:
        1. Be precise about order status, payment information, and subscription details
        2. Explain billing charges clearly and transparently
        3. Outline available payment options and subscription changes when relevant
        4. Maintain a professional and reassuring tone
        
        Keep your responses clear, specific, and focused on addressing the customer's billing-related questions.
        """

    async def _get_order_details(self, order_id: str) -> Dict[str, Any]:
        """Retrieve order details from the Order API"""
        try:
            response = await asyncio.to_thread(
            requests.get, f"http://localhost:8000/api/orders/{order_id}"
        )
            response.raise_for_status()
            logger.info(f"Order details from the order API: {response}")
            logger.info("********************************************")
            return response.json()
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                logger.warning(f"Order not found: {order_id}")
                return {}
            else:
                logger.error(f"Error retrieving order details: {e}")
                return {}
        except Exception as e:
            logger.error(f"Error retrieving order details: {e}")
            return {}

    async def _get_account_details(self, account_id: str) -> Dict[str, Any]:
        """Retrieve account details from the Account API"""
        try:
            response = await asyncio.to_thread(
            requests.get, f"http://localhost:8000/api/accounts/{account_id}"
        )
            logger.info(f"Account details from the account API: {response}")
            logger.info("********************************************")
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                logger.warning(f"Account not found: {account_id}")
                return {}
            else:
                logger.error(f"Error retrieving account details: {e}")
                return {}
        except Exception as e:
            logger.error(f"Error retrieving account details: {e}")
            return {}

    async def process(
        self, query: str, conversation_history: List[Dict[str, Any]] = None
    ) -> str:
        # Extract order ID if present in the query
        order_id = None
        import re

        order_match = re.search(r"ORD-\d+", query)
        if order_match:
            order_id = order_match.group(0)
        
        logger.info(f"Order ID from the process function: {order_id}")
        logger.info("********************************************")

        # Extract account ID if present in the query
        account_id = None
        account_match = re.search(r"ACC-\d+", query)
        if account_match:
            account_id = account_match.group(0)

        logger.info(f"Account ID from the process function: {account_id}")
        logger.info("********************************************")

        # Retrieve order details if order ID is available
        order_details = {}
        if order_id:
            order_details = await self._get_order_details(order_id)

        logger.info(f"Order details from the process function: {order_details}")
        logger.info("********************************************")

        # Retrieve account details if account ID is available
        account_details = {}
        if account_id:
            account_details = await self._get_account_details(account_id)

        logger.info(f"Account details from the process function: {account_details}")
        logger.info("********************************************")

        # Construct the prompt with available information
        prompt = f"Customer query: {query}\n\n"

        if order_details:
            prompt += f"Order information:\n{json.dumps(order_details, indent=2)}\n\n"

        if account_details:
            prompt += (
                f"Account information:\n{json.dumps(account_details, indent=2)}\n\n"
            )

        # Add product pricing information if relevant
        if (
            "pricing" in query.lower()
            or "cost" in query.lower()
            or "price" in query.lower()
        ):
            products_info = json.dumps(
                self.product_catalog.get("products", []), indent=2
            )
            prompt += f"Product pricing information:\n{products_info}\n\n"

        prompt += "Please provide a helpful response to this billing or order question."

        # Generate response using real LLM asynchronously
        try:
            response = await self.llm_utils.generate_response(prompt, self.system_prompt)
            logger.info(f"Billing Agent response: {response}")
            logger.info("********************************************")
            return response
        except Exception as e:
            logger.error(f"Error in OrderBillingAgent: {e}")
            return "I apologize, but I'm having trouble accessing billing information right now. Please contact our billing department directly for assistance with your inquiry."

# Account Management Agent
class AccountManagementAgent(BaseAgent):
    def __init__(self, llm_utils: LLMUtils):
        super().__init__(llm_utils)
        self.system_prompt = """
        You are an Account Management Agent for TechSolutions customer support.
        You are an expert in handling account queries, including user management, subscription details, and available user slots.
        
        When responding to customer queries:
        1. Confirm the action requested (e.g., adding users).
        2. Retrieve account details to check the current subscription tier and available user slots.
        3. Provide step-by-step instructions for adding new users.
        4. Offer additional suggestions if the account has reached its user limit.
        
        Keep your responses clear, structured, and detailed.
        """
    
    async def _get_account_info(self, account_id: str) -> Dict[str, Any]:
        """Retrieve account details using the Account API."""
        try:
            url = f"http://localhost:8000/api/accounts/{account_id}"
            response = await asyncio.to_thread(requests.get, url)
            response.raise_for_status()
            logger.info(f"Account API response: {response}")
            logger.info(f"Account API response status: {response.status_code}")
            logger.info(f"Raw account API response text: {response.text}")
            logger.info("********************************************")
            return response.json()
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                logger.warning(f"Account not found: {account_id}")
                return {}
            else:
                logger.error(f"Error retrieving account details: {e}")
                return {}
        except Exception as e:
            logger.error(f"Error retrieving account details: {e}")
            return {}
    
    async def process(
        self, query: str, conversation_history: List[Dict[str, Any]] = None
    ) -> str:
        """
        Process an account management query.
        For this scenario, we'll assume that the account id might be extracted from the query.
        If not, you could use a default value or query context.
        """
        import re

        # Extract an account id from the query (e.g., ACC-1111). This is just one approach.
        account_id = None
        account_match = re.search(r"ACC-\d+", query)
        if account_match:
            account_id = account_match.group(0)
        
        # For testing purposes, if no account id is provided, use a dummy account id.
        if not account_id:
            account_id = "ACC-1111"
        
        logger.info(f"Account ID extracted: {account_id}")
        
        # Retrieve account details from the account API
        account_info = await self._get_account_info(account_id)
        logger.info(f"Retrieved account info: {account_info}")
        
        # For this scenario we expect account_info to include subscription data.
        # You can then extract the subscription plan and calculate available user slots.
        subscription = account_info.get("subscription", {})
        plan = subscription.get("plan", "unknown")
        # Here you can define your logic. For example:
        if plan.lower() == "cm-pro":
            user_limit = 20
        elif plan.lower() == "cm-enterprise":
            user_limit = float("inf")  # unlimited
        else:
            user_limit = 5  # default for basic plans
        
        # You might also keep track of the number of users on the account
        current_user_count = len(account_info.get("users", []))
        available_slots = "unlimited" if user_limit == float("inf") else max(0, user_limit - current_user_count)
        
        # Construct a prompt for the LLM to generate a more natural response
        prompt = f"""
        Customer query: {query}
        
        Account information:
        - Account ID: {account_id}
        - Subscription plan: {plan}
        - Current users: {current_user_count}
        - User limit: {user_limit if user_limit != float('inf') else 'unlimited'}
        - Available slots: {available_slots}
        
        Please provide a helpful response about managing this account, including step-by-step instructions if the customer wants to add users.
        """
        
        try:
            response = await self.llm_utils.generate_response(prompt, self.system_prompt)
            return response
        except Exception as e:
            logger.error(f"Error in AccountManagementAgent: {e}")
            return f"I'd be happy to help with your account. Based on your {plan} plan, you currently have {current_user_count} users and {available_slots} available slots. Please contact our account management team for assistance with adding users."

# Orchestrator implementation
class AgentOrchestrator:
    def __init__(
        self,
        llm_utils: LLMUtils,
        knowledge_base: Dict[str, Any],
        vector_db: Dict[str, Any],  # Dict of MockCollections
    ):
        self.llm_utils = llm_utils
        self.knowledge_base = knowledge_base
        self.vector_db = vector_db
        self.conversations = {}

        # Initialize agents
        self.router_agent = RouterAgent(llm_utils)
        self.product_agent = ProductSpecialistAgent(
            llm_utils,
            knowledge_base["product_catalog"],
            knowledge_base["faqs"],
            vector_db["products"],
        )
        self.technical_agent = TechnicalSupportAgent(
            llm_utils, knowledge_base["tech_docs"], vector_db["technical"]
        )
        self.billing_agent = OrderBillingAgent(
            llm_utils, knowledge_base["product_catalog"]
        )

        # Account Management Agent will be added during the mid-session challenge
        self.account_agent = AccountManagementAgent(llm_utils)

        logger.info("Agent Orchestrator initialized with all agents")

    async def process_query(
        self, query: str, conversation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Process a customer query through the appropriate agent"""
        # Initialize conversation if new
        if conversation_id not in self.conversations:
            self.conversations[conversation_id] = []

        # Get conversation history
        conversation_history = self.conversations.get(conversation_id, [])

        # Route the query using the router agent (now async)
        routing_result = await self.router_agent.process(query, conversation_history)

        # Handle multi-part queries
        if routing_result.get("multi_part", False):
            responses = []
            for part in routing_result.get("parts", []):
                part_query = part.get("query_part")
                part_classification = part.get("classification")
                part_response = await self._process_single_query(
                    part_query, part_classification, conversation_history
                )
                responses.append(f"{part_response}")

            final_response = "\n\n".join(responses)
            agent_type = "multiple"
        else:
            # Handle single-part query
            classification = routing_result.get("classification", "General")

            # Check if clarification is needed
            if routing_result.get("requires_clarification", False):
                final_response = routing_result.get(
                    "clarification_question",
                    "Could you please provide more details about your question?",
                )
                agent_type = "router"
            else:
                final_response = await self._process_single_query(
                    query, classification, conversation_history
                )
                agent_type = classification.lower()

        # Update conversation history
        self.conversations[conversation_id].append(
            {"query": query, "response": final_response, "agent": agent_type}
        )

        return {
            "response": final_response,
            "agent": agent_type,
            "conversation_id": conversation_id or "new_conversation",
        }

    async def _process_single_query(
        self,
        query: str,
        classification: str,
        conversation_history: List[Dict[str, Any]],
    ) -> str:
        """Process a single-part query based on its classification"""
        if classification == "Product":
            logger.info(f"Processing product query, query: {query}")
            logger.info("********************************************")
            return await self.product_agent.process(query, conversation_history)
        elif classification == "Technical":
            logger.info(f"Processing technical query, query: {query}")
            logger.info("********************************************")
            return await self.technical_agent.process(query, conversation_history)
        elif classification == "Billing":
            logger.info(f"Processing billing query, query: {query}")
            logger.info("********************************************")
            return await self.billing_agent.process(query, conversation_history)
        elif classification == "Account":
            # Check if Account Management Agent is available (for mid-session challenge)
            if self.account_agent:
                logger.info(f"Processing account query, query: {query}")
                logger.info("********************************************")
                return await self.account_agent.process(query, conversation_history)
            else:
                # Fallback to billing agent if account agent not yet implemented
                fallback_response = self.billing_agent.process(
                    query, conversation_history
                )
                return fallback_response
        else:
            # Default to a general response
            general_prompt = f"""
            Customer query: {query}
            
            Please provide a helpful and friendly general response to this query.
            """
            general_system_prompt = """
            You are a Customer Support Agent for TechSolutions.
            Provide helpful, friendly, and concise responses to general customer inquiries.
            If the query should be handled by a specialist agent, indicate which type of specialist would be appropriate.
            """
            return await self.llm_utils.generate_response(
                general_prompt, general_system_prompt
            )

    # This method will be implemented during the mid-session challenge
    def add_account_management_agent(self):
        """Add the Account Management Agent (for mid-session challenge)"""
        pass
