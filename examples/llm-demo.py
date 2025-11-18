import os
import json
from dotenv import load_dotenv
from smolagents import CodeAgent, LiteLLMModel
from MangroveApp.utils.utils import Utils
from MangroveApp.domains.ai_copilot.prompts.prompts import *

load_dotenv(override=True)
strategies_dir = os.getenv("USER_STRATEGIES_DIRECTORY")
if "~" in strategies_dir:
    strategies_dir = os.path.expanduser(strategies_dir)

res = Utils.get_google_secret()

llm = LiteLLMModel(
    model_id=os.getenv("LLM_MODEL"),
    temperature=0.2,
    api_key=res.payload.data.decode("UTF-8"),
)

template = load_prompt("q_prompt")
context = load_context(os.getenv("REFERENCE_CONTEXT"))
template = prepare_prompt_templates(template=template, context=context)
agent = CodeAgent(
    tools=[],
    model=llm,
    additional_authorized_imports=[
        "pandas",
        "MangroveApp",
        "numpy",
        "MangroveApp.indicators.registry",
    ],
    prompt_templates=template,
)

user_input = input("enter the details of your strategy: ")
res = agent.run(user_input, max_steps=1)

strategy_dict = {"name": None}
# Extract JSON code using regex
json_code_match = re.search(r"\n```json\n(.*?)\n```", res, re.DOTALL)
if json_code_match:
    json_code = json_code_match.group(1)
    # Parse to dictionary
    strategy_dict = json.loads(json_code)
    print("JSON parsed to dictionary:", strategy_dict)
    with open(f"{strategies_dir}/{strategy_dict['name']}.json", "w") as f:
        json.dump(strategy_dict, f, indent=4)
else:
    print("No JSON code found")

# Extract Python code using regex
python_code_match = re.search(r"\n```python\n(.*?)\n```", res, re.DOTALL)
if python_code_match:
    python_code = python_code_match.group(1)
    # Save to file
    with open(f"{strategies_dir}/{strategy_dict['name']}.py", "w") as f:
        f.write(python_code)
    print("Python code saved to 'extracted_strategy.py'")
else:
    print("No Python code found")

# print(res)
# res = agent.run(
#     input("query the agent again: "),
#     max_steps=1,
#     reset=False,
# )

print(res)
print()

# I'd like to place an entry trade on XRP when its volume is increasing over the last three days and the rsi is > 50. I want my exit signal to be after a 5% gain or after being in the trade for 36 hours. The data is timestamped at every hour.'
# Create a strategy where we buy when the volume on the 3 previous bars is consecutively growing, and we sell when the close price is 10% greater than the purchase price.
# Hello! I'd like to create a strategy where I buy BTC when it is above its 20 day moving average, the price has been increasing over the last 3 hours, and todays volume is at least 1.5 times that of yesterdays volume. Exit when the price is up by 5%.
# hello! I'd like to create a strategy where I enter a trade when the 13 sma crosses the 52 sma upward and the volume has increased from the previous day. I want to exit the trade when the 13 crosses the 52 sma downward. set the stop loss to be 3% and the take profit to be 2x.
# buy bitcoin on coinbase when the 5 sma crosses the 20 sma upward and when the volume for is higher than yesterdays volume. Exit when the 5 sma crosses the 20 sma downward.
