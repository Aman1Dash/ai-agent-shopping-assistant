# 🛒 AI Shopping Assistant

An AI-powered shopping assistant built with LangChain, Groq LLMs, Streamlit, and SQLite. The assistant helps users discover products, retrieve ratings, manage shopping preferences, place orders, view order history, and search products using images.

## Features

* AI-powered conversational shopping assistant
* Product search with price and organic filters
* Customer rating and review lookup
* Persistent user shopping preferences
* Order placement and order history
* Image-based product search using a vision model
* Tool-calling agent powered by LangChain
* Local SQLite database for products, reviews, preferences, and orders
* Streamlit web interface

## Tech Stack

* Python
* Streamlit
* LangChain
* Groq API
* Qwen 3 32B
* Llama 4 Scout (Vision)
* SQLite

## Project Structure

```text
.
├── app.py
├── shopping_agent.py
├── database_setup.py
├── reviews_api.py
├── eval_tool_calls.py
├── store.db
└── .env
```

## Installation

Clone the repository:

```bash
git clone <repository-url>
cd <repository-folder>
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the environment:

Windows

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file:

```text
GROQ_API_KEY=your_api_key
```

Initialize the database:

```bash
python database_setup.py
```

Run the application:

```bash
streamlit run app.py
```

## Example Queries

* Show me organic honey under $20
* Show products with 4.5+ rating
* Show my saved preferences
* What have I ordered before?
* I always buy organic products
* My budget is always $15
* Show me the rating for product 7

## Evaluation

Run the tool-calling evaluation:

```bash
python eval_tool_calls.py
```

## Architecture

```
User
   │
   ▼
Streamlit UI
   │
   ▼
LangChain Agent
   │
   ▼
Groq LLM
   │
   ├── search_products
   ├── get_rating
   ├── checkout
   ├── get_order_history
   ├── save_user_preferences
   ├── get_user_preferences
   └── describe_product_image
            │
            ▼
         SQLite Database
```

## Future Improvements

* RAG-based product recommendations
* Authentication and user accounts
* Payment gateway integration
* Inventory management
* External e-commerce API integration
* Recommendation engine
* Multi-agent architecture


