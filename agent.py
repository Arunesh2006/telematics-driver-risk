import os
from openhands.sdk import LLM, Agent, Conversation, Tool
from openhands.tools.file_editor import FileEditorTool
from openhands.tools.terminal import TerminalTool

# 1. Authenticate (Caching disabled for subscription compatibility)
llm = LLM.subscription_login(
    vendor="openai", 
    model="gpt-5.2-codex",
    prompt_cache_retention=None,
    caching_prompt=False
)

# 2. Initialize the agent with execution tools
agent = Agent(
    llm=llm,
    tools=[
        Tool(name=TerminalTool.name),
        Tool(name=FileEditorTool.name)
    ]
)

# 3. Read your detailed prompt from the markdown file
prompt_file_path = os.path.join(os.getcwd(), "prompt.md")
with open(prompt_file_path, "r") as file:
    user_prompt = file.read()

# 4. Start the conversation
workspace_dir = os.getcwd()
conversation = Conversation(agent=agent, workspace=workspace_dir)

print("Reading prompt.md and sending instructions to OpenHands...")
conversation.send_message(user_prompt)
conversation.run()
