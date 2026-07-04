Qwen acts like the manager of your shopping assistant.

Qwen specializes in
Tool calling
Multi-step reasoning
Following instructions
Conversation
Planning
Decision making

Example:

User wants honey

↓

Search database

↓

Check ratings

↓

Recommend best products

It decides:

Which tool to call
When to call it
Which information to return
How to respond to the user

Qwen (llm)
llm = ChatGroq(model="qwen/qwen3-32b")

This is your main shopping assistant.

It is responsible for understanding the user's request, deciding which tools to call, and generating the final response.

It does not look at images directly.

It performs tasks like:

User says

I want organic honey below $20 with 4.5+ rating.

Qwen thinks:

The user wants products.

↓

Call search_products()

↓

Get matching products

↓

Call get_rating()

↓

Remove products below 4.5

↓

Format the response.

Another example:

User says

Order number 2

Qwen thinks

Find product ID from previous message

↓

Call checkout()

↓

Confirm the order

Llama (vision_llm)
vision_llm = ChatGroq(
    model="meta-llama/llama-4-scout-17b-16e-instruct"
)

This model is used only for image understanding.

It never talks to the user.

It never searches the database.

It never places orders.

Its only job is:

"Look at an image and describe what is inside it."

Suppose the uploaded image is

A bottle of organic honey

Llama receives

the image
your prompt
Look at this product image.

Return

product_type

search_query

is_organic

description

Llama responds

{
    "product_type": "honey",
    "search_query": "honey",
    "is_organic": true,
    "description": "Bottle of organic raw honey"
}

After returning this JSON, Llama's job is finished.

Llama specializes in
Understanding images
Recognizing products
Reading labels
Detecting logos
Identifying colors and packaging

Example:

User uploads image

↓

"This is organic honey."

↓

Return JSON

====

They work together

Suppose the user uploads

Organic honey bottle

The execution is

User
      │
      ▼
Qwen receives

"I uploaded an image."

      │
      ▼
Qwen decides

"I need image analysis."

      │
      ▼
Calls

describe_product_image()
      │
      ▼
describe_product_image()

calls

Llama Vision
      │
      ▼
Llama looks at image

↓

Returns

{
    search_query:"honey",
    is_organic:true
}

      │
      ▼
Qwen receives JSON

↓

Calls

search_products()

↓

Gets products

↓

Calls

get_rating()

↓

Formats final response

↓

Returns product list to user

===
Think of them as two employees
Employee 1 — Qwen

Role:

Shopping Assistant

Responsibilities:

Talks to customers
Understands requests
Searches products
Checks ratings
Places orders
Decides which tools to use
Employee 2 — Llama Vision

Role:

Image Expert

Responsibilities:

Looks at uploaded images
Identifies products
Determines whether they are organic
Returns structured information

It does not:

Search the database
Recommend products
Place orders
Talk to the customer
In your application
User
        │
        ▼
Qwen
(Main shopping assistant)
        │
        ├──────────────► search_products()
        │
        ├──────────────► get_rating()
        │
        ├──────────────► checkout()
        │
        └──────────────► describe_product_image()
                               │
                               ▼
                    Llama Vision
                    (Looks at image)
                               │
                               ▼
                    Returns JSON
                               │
                               ▼
                    Qwen continues the shopping workflow

So Qwen is the orchestrator that manages the shopping conversation and tool usage, while Llama Vision is a specialized image-analysis model that is invoked only when an uploaded image needs to be understood. Once Llama returns structured product attributes, Qwen uses that information to search your SQLite database, retrieve ratings, and present similar products to the user.

====
reviews_api.py file:
This file acts as a small API layer between your agent and the reviews table in store.db.

1. Sets the database location
DB_PATH = os.path.join(os.path.dirname(__file__), "store.db")

Finds the store.db file in the same folder.

2. get_product_rating(product_id)
get_product_rating(1)

Runs this SQL:

SELECT AVG(rating), COUNT(*)
FROM reviews
WHERE product_id = 1;

Suppose the reviews are:

5
4
5
4.5

It calculates:

Average = 4.63
Count = 4

Returns:

{
    "product_id": 1,
    "average_rating": 4.63,
    "review_count": 4
}

Your shopping agent calls this when it needs the rating of one product.

3. get_ratings_for_products(product_ids)
get_ratings_for_products([1,3,5,7])

Runs one SQL query:

SELECT product_id, AVG(rating), COUNT(*)
FROM reviews
WHERE product_id IN (1,3,5,7)
GROUP BY product_id;

Returns something like:

[
    {"product_id":1,"average_rating":4.63,"review_count":4},
    {"product_id":3,"average_rating":4.83,"review_count":3},
    {"product_id":5,"average_rating":4.62,"review_count":4},
    {"product_id":7,"average_rating":4.75,"review_count":4}
]

This is more efficient than querying each product individually.

4. if __name__ == "__main__":

This is only for testing.

Running

python reviews_api.py

prints ratings to verify the functions work.

It is not executed when shopping_agent.py imports this file.

Overall purpose
shopping_agent.py
        │
        ▼
reviews_api.py
        │
        ▼
store.db
        │
        ▼
reviews table

It hides the SQL details and provides simple Python functions that return product ratings.
===
shopping_agent.py:

This file contains the entire business logic of your AI shopping assistant.

1. Imports

Imports everything needed:

sqlite3 → access store.db
ChatGroq → use AI models
@tool → expose Python functions to the agent
get_product_rating() → reuse the reviews API
2. Creates two AI models
llm = ChatGroq(...)
vision_llm = ChatGroq(...)
llm → handles conversation, reasoning, and tool calling.
vision_llm → analyzes uploaded product images.
3. Defines four tools
search_products()

Searches the products table using:

keyword
max price
organic filter

Returns matching products as JSON.

get_rating()

Calls

get_product_rating(product_id)

to get:

average rating
review count

Returns JSON.

checkout()

Looks up the product, inserts a row into the orders table, commits it, and returns an order confirmation.

describe_product_image()
Opens the uploaded image.
Converts it to Base64.
Sends it to the vision model.
Gets back JSON like:
{
  "search_query":"honey",
  "is_organic":true
}
4. Creates the AI agent
agent = create_agent(...)

This connects:

Qwen model
all four tools
system prompt

Now the model can decide which tool to call.

5. System prompt

The prompt teaches the agent the workflow.

For example:

User wants products → call search_products()
Need ratings → call get_rating()
User confirms purchase → call checkout()
User uploads image → call describe_product_image()

The agent follows these instructions while answering.

6. Test block
if __name__ == "__main__":

Runs a sample query:

I want organic honey with 4.5+ rating and less than $20.

The agent performs the full workflow and prints the final response.

Overall flow
User
   │
   ▼
Qwen (main agent)
   │
   ├── search_products()
   ├── get_rating()
   ├── checkout()
   └── describe_product_image()
             │
             ▼
      Llama Vision
             │
             ▼
        SQLite Database
             │
             ▼
     Final response to user

In short, this file is the brain of your application: it defines the AI models, the tools the AI can use, the rules it must follow, and how it interacts with your database.

===
app.py :

This file is the Streamlit frontend (UI). It handles user interaction and delegates all AI work to shopping_agent.py.

1. Imports

Imports:

streamlit → build the UI.
tempfile → temporarily save uploaded images.
agent → the AI shopping agent.
2. Configures the page
st.set_page_config(...)

Sets the browser tab title, icon, and layout.

3. Builds the image upload sidebar

Lets the user:

upload an image
preview it
click "Find similar products"

When clicked:

saves the image to a temporary file
creates a prompt containing the image path
stores it in chat history
reruns the app
4. Maintains chat history
st.session_state.messages

Stores the conversation so it persists across Streamlit reruns.

Example:

User: I want honey

Assistant: ...

User: Order number 1
5. Displays previous messages

Loops through chat history and displays each message.

For image uploads, it shows a friendly label like:

Searching by image: honey.jpg

instead of the temporary file path.

6. Processes uploaded images

If an image is waiting to be processed:

agent.invoke(...)

calls the AI agent.

The agent:

analyzes the image
searches products
gets ratings
returns a response

The UI simply displays it.

7. Processes text messages

When the user types:

I want organic honey

it:

stores the message
calls
agent.invoke(...)
displays the AI's reply
saves the reply in chat history
Overall flow
User
   │
   ▼
Streamlit UI (app.py)
   │
   ├── Upload image
   ├── Chat input
   ├── Display messages
   └── Maintain session state
          │
          ▼
shopping_agent.py
          │
          ▼
SQLite + AI Models
          │
          ▼
Response shown in UI

In short: app.py contains no shopping logic. Its job is to collect user input, call the AI agent, and display the results.

===
Eval: 1) Tool call accuracy eval - build a small test set of user queries with expected tool calls and expected parameters. (e.g. "organic honey under $20" should always call search_products with is_organic=True and max_price=20). Assert that the agent calls the right tools with the right parameters.
-This feature should verify that the agent uses the correct tool with the correct arguments, not just that it produces the correct final answer.

For each test case:

Provide a user query
Example: "Show me organic honey under $20."
Define the expected tool call
Tool: search_products
Define the expected parameters
query="honey"
is_organic=True
max_price=20
Run the agent
Capture the actual tool call
Which tool was called?
What parameters were passed?
Compare expected vs. actual
If both match → PASS
Otherwise → FAIL

Example test cases:

User Query	Expected Tool	Expected Parameters
organic honey under $20	search_products	query="honey", is_organic=True, max_price=20
Rate product 7	get_rating	product_id=7
Order item 5	checkout	product_id=5
What have I ordered before?	get_order_history	None
Remember I prefer organic	save_user_preferences	preferred_organic=True

What this accomplishes:

Prevents regressions when you change prompts or tools.
Confirms the agent is selecting the correct tool every time.
Confirms the tool arguments are parsed correctly.
Gives an automated PASS/FAIL report instead of requiring manual testing after every code change.