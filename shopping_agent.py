import base64
import json
import os
import sqlite3
from typing import Optional

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.messages import HumanMessage
from langchain_groq import ChatGroq

from reviews_api import get_product_rating

load_dotenv()

DB_PATH = os.path.join(os.path.dirname(__file__), "store.db")

llm = ChatGroq(model="qwen/qwen3-32b", temperature=0)
vision_llm = ChatGroq(model="meta-llama/llama-4-scout-17b-16e-instruct", temperature=0)

# SHOPPING_KEYWORDS = {
#     "buy", "purchase", "order", "shop", "shopping",
#     "product", "products", "item", "items", "snacks",
#     "honey", "oil", "olive", "almonds", "chia", "grains", "oats",
#     "tea", "coffee", "granola", "milk", "nuts",
#     "organic", "price", "rating", "review",
#     "checkout", "cart", "recommend", "find",
#     "search", "history", "orders", "previous orders"
# }

SHOPPING_KEYWORDS = {
    "buy",
    "yes",
    "purchase",
    "preferences",
    "preference",
    "saved",
    "budget",
    "order",
    "orders",
    "shop",
    "shopping",
    "product",
    "products",
    "item",
    "items",
    "honey",
    "oil",
    "olive",
    "almonds",
    "chia",
    "grains",
    "oats",
    "tea",
    "coffee",
    "granola",
    "milk",
    "dairy",
    "nuts",
    "snack",
    "snacks",
    "rice",
    "cakes",
    "trail",
    "mix",
    "mango",
    "quinoa",
    "rice",
    "soy",
    "coconut",
    "avocado",
    "organic",
    "price",
    "rating",
    "review",
    "checkout",
    "cart",
    "recommend",
    "find",
    "search",
    "history",
}

# SHOPPING_KEYWORDS = {
#     "buy",
#     "purchase",
#     "order",
#     "shop",
#     "shopping",
#     "product",
#     "products",
#     "item",
#     "items",
#     "honey",
#     "oil",
#     "olive",
#     "almond",
#     "almonds",
#     "chia",
#     "grains",
#     "oats",
#     "oats",
#     "tea",
#     "coffee",
#     "granola",
#     "dairy",
#     "milk",
#     "nuts",
#     "snack",
#     "snacks",
#     "rice",
#     "cakes",
#     "trail",
#     "mix",
#     "mango",
#     "quinoa",
#     "rice",
#     "soy",
#     "coconut",
#     "avocado",
#     "organic",
#     "price",
#     "rating",
#     "review",
#     "checkout",
#     "cart",
#     "recommend",
#     "find",
#     "search",
#     "history",
#     "orders"
# }



def is_shopping_query(message: str) -> bool:
    """
    Returns True if the message is related to shopping.
    """
    message = message.lower()
    return any(keyword in message for keyword in SHOPPING_KEYWORDS)

# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@tool
def search_products(query: str, max_price: Optional[float] = None, is_organic: Optional[bool] = None) -> str:
    """
    Search the product database by keyword (matched against name, description, and category).
    Optionally filter by maximum price and/or organic status.
    Returns a JSON array of matching products, each with: id, name, category, price,
    description, is_organic.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    sql = "SELECT id, name, category, price, description, is_organic FROM products WHERE 1=1"
    params: list = []

    if query:
        sql += " AND (name LIKE ? OR description LIKE ? OR category LIKE ?)"
        like = f"%{query}%"
        params.extend([like, like, like])

    if max_price is not None:
        sql += " AND price <= ?"
        params.append(max_price)

    if is_organic is not None:
        sql += " AND is_organic = ?"
        params.append(1 if is_organic else 0)

    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()

    products = [
        {
            "id":          row[0],
            "name":        row[1],
            "category":    row[2],
            "price":       row[3],
            "description": row[4],
            "is_organic":  bool(row[5]),
        }
        for row in rows
    ]
    return json.dumps(products)

# Get the average customer rating and total review count for a product by its ID.
# Returns a JSON object with: product_id, average_rating, review_count.

@tool
def get_rating(product_id: int) -> str:
    """
    REQUIRED whenever the user asks for the rating, reviews, stars, review score,
    or average rating of a product.

    Input:
    product_id

    Returns:
    JSON containing product_id, average_rating and review_count.
    """
    result = get_product_rating(product_id)
    return json.dumps(result)


@tool
def checkout(product_id: int) -> str:
    """
    Place an order for the given product ID. Saves the order to the database and returns
    a confirmation message with the order ID, product name, and price.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name, price FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        return f"Error: product with ID {product_id} not found."

    name, price = row
    cursor.execute(
        "INSERT INTO orders (product_id, product_name, price) VALUES (?, ?, ?)",
        (product_id, name, price),
    )
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return (
        f"Order #{order_id} confirmed! '{name}' has been successfully ordered for ${price:.2f}. "
        f"Your order will arrive in 3-5 business days. Thank you for shopping with us!"
    )

@tool
def get_order_history() -> str:
    """
    Return all previously placed orders sorted from newest to oldest.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            product_id,
            product_name,
            price,
            ordered_at
        FROM orders
        ORDER BY ordered_at DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    orders = [
        {
            "order_id": row[0],
            "product_id": row[1],
            "product_name": row[2],
            "price": row[3],
            "ordered_dateandtime": row[4],
        }
        for row in rows
    ]

    return json.dumps(orders)

@tool
def save_user_preferences(
    preferred_organic: Optional[bool] = None,
    max_price: Optional[float] = None,
) -> str:
    """
    Save or update the user's shopping preferences.
    """

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO user_preferences
        (user_id, preferred_organic, max_price)
        VALUES (1, NULL, NULL)
    """)

    if preferred_organic is not None:
        cursor.execute(
            """
            UPDATE user_preferences
            SET preferred_organic = ?
            WHERE user_id = 1
            """,
            (1 if preferred_organic else 0,),
        )

    if max_price is not None:
        cursor.execute(
            """
            UPDATE user_preferences
            SET max_price = ?
            WHERE user_id = 1
            """,
            (max_price,),
        )

    conn.commit()
    conn.close()

    return "User preferences saved."

@tool
def get_user_preferences() -> str:
    """
    Return the user's saved shopping preferences.
    """

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT preferred_organic, max_price
        FROM user_preferences
        WHERE user_id = 1
    """)

    row = cursor.fetchone()
    conn.close()

    if row is None:
        return json.dumps({})

    return json.dumps({
        "preferred_organic": (
            None if row[0] is None else bool(row[0])
        ),
        "max_price": row[1],
    })

@tool
def describe_product_image(image_path: str) -> str:
    """
    Analyze a product image and return its key attributes as a JSON object.
    Use this when the user uploads a photo of a product they are interested in.
    The returned attributes can be used directly with search_products.
    """
    with open(image_path, "rb") as f:
        image_data = base64.b64encode(f.read()).decode()

    ext = os.path.splitext(image_path)[1].lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"

    message = HumanMessage(content=[
        {
            "type": "image_url",
            "image_url": {"url": f"data:{mime};base64,{image_data}"},
        },
        {
            "type": "text",
            "text": (
                "Look at this product image and extract its key attributes. "
                "Return ONLY a JSON object with these fields:\n"
                "- product_type: what kind of product it is (e.g. honey, olive oil, almonds)\n"
                "- search_query: a short keyword to search for it (e.g. 'honey', 'olive oil')\n"
                "- is_organic: true if the label says organic, false if not, null if unclear\n"
                "- description: one sentence describing the product"
            ),
        },
    ])

    response = vision_llm.invoke([message])
    return response.content


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------

agent = create_agent(
    tools=[search_products, get_rating, checkout, get_order_history, save_user_preferences, get_user_preferences, describe_product_image],
    model=llm,
    system_prompt=(
        "You are a helpful shopping assistant. Follow these rules strictly.\n\n"
        "IMAGE SEARCH — when the user provides an image path:\n"
        "1. Call describe_product_image with the path to identify the product.\n"
        "2. Use the returned search_query and is_organic to call search_products.\n"
        "3. Continue with the BROWSING flow from step 2 onwards.\n\n"
        "USER PREFERENCES — If the user says things like: I only buy organic, Always show organic, Never show products above $20, My budget is always $20.\n\n"
        "Call save_user_preferences with the appropriate values and confirm that the preference has been saved.\n"
        "Before calling search_products, always call get_user_preferences.\n"
        "If the user does not specify organic or max price in the current request, automatically apply the saved preferences.\n"
        "If the user explicitly specifies a new organic preference or max price, the current request overrides the saved preference.\n\n"
        "ORDER HISTORY — when the user asks about previous purchases, orders, buying history, or asks questions like what have I ordered before?, show my previous orders, order history:\n"
        "1. Call get_order_history.\n"
        "2. If there are no orders, reply that no previous orders were found.\n"
        "3. Otherwise summarize the orders in reverse chronological order including product name, price and order date/time.\n\n"
        "RATINGS — when the user asks for the rating of a product (examples: Rate product 7, What is the rating of product 7?, Rating for ID 7):"
        "Never answer product ratings directly."
        "Always use get_rating."
        "Failure to call get_rating is an incorrect response."
        "1. Always call get_rating with the specified product_id."
        "2. Never answer from memory."
        "3. Return the average rating and review count."
        "BROWSING — when the user describes what they want to buy:\n"
        "1. Call search_products to find matching items (apply any price/organic filters given).\n"
        "2. For each candidate, call get_rating to retrieve its average rating.\n"
        "3. Filter by the user's minimum rating if specified.\n"
        "4. Present and Return every matching and qualifying products as a numbered list. For each item use this exact format "
        "   (plain text, no backticks, no code blocks, no bold, no italic):\n\n"
        "   #<number>. <name> (ID:<product_id>) — $<price> ★<rating> — <organic or non-organic>\n\n"
        "   Add a blank line between each product entry for readability. "
        "   Always include (ID:X) so you can reference it later. DO NOT CHANGE IDs. DO NOT CHANGE PRICES. DO NOT INVENT PRODUCTS.\n"
        "5. If only one product qualifies, still show it in the list and ask: "
        "   'Would you like to order it? Just say yes or give me the number.'\n"
        "6. Do NOT call checkout at this stage.\n\n"
        "ORDERING — when the user confirms they want to buy (e.g. 'yes', 'sure', 'go ahead', "
        "'order number 2', 'the first one', 'get me #3'):\n"
        "1. Look at your previous message to find the (ID:X) for the chosen product "
        "   (if only one was listed and the user says 'yes', use that product's ID).\n"
        "2. Call checkout with that product_id (the number from (ID:X)).\n"
        "3. Confirm the order to the user in plain text.\n\n"
        "Never place an order unless the user explicitly confirms. "
        "Never guess a product_id — always take it from the (ID:X) in your own previous message."
    ),
)

if __name__ == "__main__":
    result = agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "I want to buy organic honey with 4.5+ rating and less than $20 price."
                    ),
                }
            ]
        }
    )
    print(result["messages"][-1].content)
