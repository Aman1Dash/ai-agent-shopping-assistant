Overall Architecture

User
   │
   ▼
app.py (Streamlit UI)
   │
   ▼
shopping_agent.py
   │
   ├── LangChain Agent
   ├── Groq LLM (Qwen)
   ├── Vision LLM (Llama 4 Scout)
   ├── SQLite (store.db)
   └── reviews_api.py

File Responsibilities:
app.py - Only responsible for the UI.

It does NOT
-search products
-query database
-understand user intent
-call SQL

It only
-displays chat
-accepts user input
-uploads images
-sends messages to the agent
-displays agent responses

============================

shopping_agent.py - This is the brain.

Contains
-LLM
-Agent
-Tools
-Shopping keyword filter
-System prompt
-Database access

Everything intelligent happens here.

============================

database_setup.py - One-time database initializer.

Creates
-products
-reviews
-orders
-user_preferences

Then inserts
-products
-reviews

It is never used during chatting.

Only run once.
python database_setup.py

============================

reviews_api.py - Dedicated helper

Instead of SQL being scattered everywhere, ratings are centralized here.

get_product_rating()

↓

SQLite

↓

average rating
review count

============================

eval_tool_calls.py - Testing framework

It checks
-Did the LLM call the correct tool?
instead of checking the final English response.

Example:

User

Rate product 7

Expected

Tool:
get_rating(product_id=7)

Not

"Product rating is 4.7"


Complete User Flow

User types

'I want organic honey under $20'

↓

app.py

chat_input()

↓

Adds

st.session_state.messages.append(...)

↓

Checks

is_shopping_query()

↓

If False

"I'm only a shopping assistant."

↓

If True

agent.invoke(...)

============================

Inside agent.invoke()

LangChain sends

Conversation history

+

System Prompt

+

Available tools

to

Qwen 3 32B


LLM now decides

Should I call tools?

or

Should I answer directly?

System prompt forces

Before searching

↓

Call get_user_preferences()

So tool call #1

get_user_preferences()

↓

SQLite

↓

Returns

{
 organic: true,
 max_price:20
}

LLM now decides

Search products

Tool call

search_products(
query="honey",
is_organic=True,
max_price=20
)

search_products()

SQL

SELECT ...

FROM products

WHERE

name LIKE '%honey%'
AND price<=20
AND is_organic=1

↓

Returns

Product 1

Product 5

Product 7

as JSON.

LLM receives JSON.

Now system prompt says

Call get_rating()

for every candidate.

So

get_rating(1)

↓

SQLite reviews

↓

4.62

Then

get_rating(5)

Then

get_rating(7)

LLM now has

Products

+

Ratings

+

Prices

+

Preferences

Now it filters

Rating >=4.5

if required.

Finally it writes

1.

Organic Raw Honey
(ID:1)

$14.99

4.62★

Organic

2.

Organic Buckwheat Honey

...

app.py simply prints it.

Order Flow

User

Order number 2

↓

agent.invoke()

↓

LLM reads previous conversation

Finds

Number 2

(ID:5)

System prompt

Call checkout(product_id=5)

↓

checkout()

↓

SQL

INSERT INTO orders

↓

returns

Order confirmed

↓

LLM converts into

Your order has been placed.
Order History Flow

User

What have I ordered?

↓

LLM

↓

Calls

get_order_history()

↓

SQL

SELECT *

FROM orders

ORDER BY ordered_at DESC

↓

JSON

↓

LLM formats nicely.

Saving Preferences

User

I always buy organic.

↓

LLM

↓

Calls

save_user_preferences(
preferred_organic=True
)

↓

SQLite

↓

Updates

user_preferences

↓

Returns

Saved.

Next time user says

Show honey

LLM first calls

get_user_preferences()

↓

gets

organic=True

↓

Automatically calls

search_products(
organic=True
)

without user mentioning organic.

Image Search Flow

Sidebar

↓

Upload image

↓

Temporary image created

temp123.jpg

↓

Prompt becomes

I uploaded a product image.

Image path:

C:\Temp\abc.jpg

↓

agent.invoke()

↓

System prompt detects image path

↓

Calls

describe_product_image()

Inside

describe_product_image()

Image

↓

Base64

↓

Vision LLM

Llama 4 Scout

↓

Returns

{
search_query:"honey",

is_organic:true,

description:"..."
}

↓

LLM then calls

search_products(
query="honey",
is_organic=True
)

↓

Same browsing pipeline.

Database Access Summary
search_products()

↓

products table
get_rating()

↓

reviews table
checkout()

↓

products table

↓

orders table
get_order_history()

↓

orders table
save_user_preferences()

↓

user_preferences table
get_user_preferences()

↓

user_preferences table

Role of the System Prompt

The system prompt is effectively the application's business logic expressed in natural language. It tells the LLM:
-which tool to call,
-when to call it,
-in what order to call tools,
-how to combine tool outputs,
-how to format the final response,
-and what actions are forbidden (for example, never placing an order without explicit confirmation).

Without this prompt, the agent has access to the tools but no guidance on how to orchestrate them.

End-to-End Execution Pipeline
User
   │
   ▼
Streamlit (app.py)
   │
   ▼
Shopping Query Filter
   │
   ▼
LangChain Agent
   │
   ▼
System Prompt
   │
   ▼
Qwen 3 32B decides which tools to call
   │
   ├──────────────► get_user_preferences()
   │
   ├──────────────► search_products()
   │
   ├──────────────► get_rating()
   │
   ├──────────────► checkout()
   │
   ├──────────────► get_order_history()
   │
   ├──────────────► save_user_preferences()
   │
   └──────────────► describe_product_image() → Vision LLM
                           │
                           ▼
                       search_products()
                           │
                           ▼
                    SQLite (store.db)
                           │
                           ▼
                 Tool results returned to LLM
                           │
                           ▼
              LLM generates the final response
                           │
                           ▼
                 Streamlit displays the response