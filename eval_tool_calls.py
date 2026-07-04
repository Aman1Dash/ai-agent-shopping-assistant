from shopping_agent import agent

TEST_CASES = [
    {
        "query": "What are my shopping preferences?",
        "tool": "get_user_preferences",
        "args": {}
    },
    {
        "query": "Show my order history.",
        "tool": "get_order_history",
        "args": {}
    },
   
    {
        "query": "What's the average rating of product 25?",
        "tool": "get_rating",
        "args": {
            "product_id": 25
        }
    },
    {
        "query": "How many reviews does product 1 have?",
        "tool": "get_rating",
        "args": {
            "product_id": 1
        }
    },
    {
        "query": "I only buy organic food.",
        "tool": "save_user_preferences",
        "args": {
            "preferred_organic": True
        }
    },
    {
        "query": "Always keep my budget under $10.",
        "tool": "save_user_preferences",
        "args": {
            "max_price": 10
        }
    },
    {
        "query": "Show my saved preferences.",
        "tool": "get_user_preferences",
        "args": {}
    },
    {
        "query": "My budget is always $15.",
        "tool": "save_user_preferences",
        "args": {
            "max_price": 15
        }
    },
    {
        "query": "Show me organic honey under $20",
        "tool": "get_user_preferences",
        "args": {}
    },
    {
        "query": "Show me the rating for product 7.",
        "tool": "get_rating",
        "args": {
            "product_id": 7
        }
    },
    
    {
        "query": "I always buy organic products",
        "tool": "save_user_preferences",
        "args": {
            "preferred_organic": True
        }
    }
    
]


def run_eval():

    passed = 0

    for test in TEST_CASES:

        result = agent.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": test["query"]
                    }
                ]
            }
        )

        tool_calls = []

        for message in result["messages"]:

            if hasattr(message, "tool_calls") and message.tool_calls:
                tool_calls.extend(message.tool_calls)

        if not tool_calls:
            print(f"❌ {test['query']}")
            print("No tool called\n")
            continue

        actual = tool_calls[0]

        actual_name = actual["name"]
        actual_args = actual["args"]

        if actual_name != test["tool"]:
            print(f"❌ {test['query']}")
            print(f"Expected tool : {test['tool']}")
            print(f"Actual tool   : {actual_name}\n")
            continue

        failed = False

        for key, expected in test["args"].items():

            if actual_args.get(key) != expected:
                failed = True
                print(f"❌ {test['query']}")
                print(f"{key}")
                print(f"Expected : {expected}")
                print(f"Actual   : {actual_args.get(key)}\n")

        if not failed:
            passed += 1
            print(f"✅ {test['query']}")

    print(f"\nPassed {passed}/{len(TEST_CASES)}")


if __name__ == "__main__":
    run_eval()