import asyncio
from azure.identity import DefaultAzureCredential
from mcp.client.streamable_http import streamablehttp_client
from mcp import ClientSession

##URL = "https://aif-reso11-demo-mailsender-dev-eastus2.services.ai.azure.com/api/projects/aif-proj11-demo-mailsender-dev-eastus2 (aif-reso11-demo-mailsender-dev-eastus2/aif-proj11-demo-mailsender-dev-eastus2)/toolboxes/test-toolbox/mcp?api-version=v1"
URL = "https://aif-reso11-demo-mailsender-dev-eastus2.services.ai.azure.com/api/projects/aif-proj11-demo-mailsender-dev-eastus2/toolboxes/test-toolbox/mcp?api-version=v1"
token = DefaultAzureCredential().get_token("https://ai.azure.com/.default").token
headers = {"Authorization": f"Bearer {token}"}

import json

async def main():
    async with streamablehttp_client(URL, headers=headers) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            r = await session.call_tool(
                "call_tool",
                {
                    "name": "srchdemomailsenderdevwf1wm0_c0v7cp",
                    "arguments": {"query": "Clearances  policy"},
                },
            )
            print("isError:", r.isError)
            for c in r.content:
                print(getattr(c, "text", c))

asyncio.run(main())