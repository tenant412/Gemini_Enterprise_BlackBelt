from vertexai import agent_engines

# Replace RESOURCE_ID with your deployed Agent Engine resource id

resource_id = "3626392208300572672"

adk_app = agent_engines.get(resource_id)

# Query the agent
query = "Help me with Null Pointer Exception error"
for event in adk_app.stream_query(user_id="your_user_id", message=query):
    print(event)
