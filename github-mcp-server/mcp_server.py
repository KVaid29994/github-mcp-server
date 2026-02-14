import os
import asyncio
import httpx
from typing import Any
from dotenv import load_dotenv
from mcp.server import Server
from mcp.types import Tool, TextContent

# Load environment variables
load_dotenv()

# Initialize the server
app = Server("github-mcp-server")

# GitHub API configuration
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_API_BASE = "https://api.github.com"

headers = {
    "Authorization": f"token {GITHUB_TOKEN}",
    "Accept": "application/vnd.github.v3+json"
}


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List all available GitHub tools."""
    return [
        Tool(
            name="search_repositories",
            description="Search for GitHub repositories",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query (e.g., 'language:python stars:>100')"
                    },
                    "per_page": {
                        "type": "integer",
                        "description": "Number of results (max 100)",
                        "default": 10
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="get_repository",
            description="Get detailed information about a repository",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string", "description": "Repository owner"},
                    "repo": {"type": "string", "description": "Repository name"}
                },
                "required": ["owner", "repo"]
            }
        ),
        Tool(
            name="list_issues",
            description="List issues for a repository",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string"},
                    "repo": {"type": "string"},
                    "state": {
                        "type": "string",
                        "enum": ["open", "closed", "all"],
                        "default": "open"
                    }
                },
                "required": ["owner", "repo"]
            }
        ),
        Tool(
            name="create_issue",
            description="Create a new issue",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string"},
                    "repo": {"type": "string"},
                    "title": {"type": "string"},
                    "body": {"type": "string", "default": ""}
                },
                "required": ["owner", "repo", "title"]
            }
        ),
        Tool(
            name="get_user_repos",
            description="Get repositories for a user",
            inputSchema={
                "type": "object",
                "properties": {
                    "username": {"type": "string"}
                },
                "required": ["username"]
            }
        ),
        Tool(
            name="get_file_content",
            description="Get content of a file from a repository",
            inputSchema={
                "type": "object",
                "properties": {
                    "owner": {"type": "string"},
                    "repo": {"type": "string"},
                    "path": {"type": "string", "description": "Path to file"}
                },
                "required": ["owner", "repo", "path"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool calls."""
    
    async with httpx.AsyncClient() as client:
        
        if name == "search_repositories":
            query = arguments["query"]
            per_page = arguments.get("per_page", 10)
            
            response = await client.get(
                f"{GITHUB_API_BASE}/search/repositories",
                headers=headers,
                params={"q": query, "per_page": per_page}
            )
            response.raise_for_status()
            data = response.json()
            
            results = []
            for repo in data.get("items", []):
                results.append(
                    f"📦 {repo['full_name']}\n"
                    f"   ⭐ {repo['stargazers_count']} stars\n"
                    f"   🔗 {repo['html_url']}\n"
                    f"   📝 {repo.get('description', 'No description')}\n"
                )
            
            return [TextContent(
                type="text",
                text=f"Found {data['total_count']} repositories:\n\n" + "\n".join(results)
            )]
        
        elif name == "get_repository":
            owner = arguments["owner"]
            repo = arguments["repo"]
            
            response = await client.get(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}",
                headers=headers
            )
            response.raise_for_status()
            data = response.json()
            
            result = (
                f"📦 {data['full_name']}\n\n"
                f"Description: {data.get('description', 'No description')}\n"
                f"⭐ Stars: {data['stargazers_count']}\n"
                f"🔀 Forks: {data['forks_count']}\n"
                f"📝 Language: {data.get('language', 'Not specified')}\n"
                f"🔗 URL: {data['html_url']}\n"
                f"📅 Created: {data['created_at']}\n"
                f"🔄 Updated: {data['updated_at']}\n"
                f"🔓 Open Issues: {data['open_issues_count']}\n"
            )
            
            return [TextContent(type="text", text=result)]
        
        elif name == "list_issues":
            owner = arguments["owner"]
            repo = arguments["repo"]
            state = arguments.get("state", "open")
            
            response = await client.get(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}/issues",
                headers=headers,
                params={"state": state, "per_page": 10}
            )
            response.raise_for_status()
            issues = response.json()
            
            if not issues:
                return [TextContent(type="text", text=f"No {state} issues found.")]
            
            results = []
            for issue in issues:
                results.append(
                    f"#{issue['number']} - {issue['title']}\n"
                    f"   State: {issue['state']}\n"
                    f"   👤 {issue['user']['login']}\n"
                    f"   🔗 {issue['html_url']}\n"
                )
            
            return [TextContent(
                type="text",
                text=f"Issues for {owner}/{repo}:\n\n" + "\n".join(results)
            )]
        
        elif name == "create_issue":
            owner = arguments["owner"]
            repo = arguments["repo"]
            title = arguments["title"]
            body = arguments.get("body", "")
            
            response = await client.post(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}/issues",
                headers=headers,
                json={"title": title, "body": body}
            )
            response.raise_for_status()
            issue = response.json()
            
            return [TextContent(
                type="text",
                text=f"✅ Issue created!\n#{issue['number']} - {issue['title']}\n🔗 {issue['html_url']}"
            )]
        
        elif name == "get_user_repos":
            username = arguments["username"]
            
            response = await client.get(
                f"{GITHUB_API_BASE}/users/{username}/repos",
                headers=headers,
                params={"type": "owner", "per_page": 10}
            )
            response.raise_for_status()
            repos = response.json()
            
            results = []
            for repo in repos:
                results.append(
                    f"📦 {repo['name']}\n"
                    f"   ⭐ {repo['stargazers_count']} stars\n"
                    f"   🔗 {repo['html_url']}\n"
                )
            
            return [TextContent(
                type="text",
                text=f"Repositories for @{username}:\n\n" + "\n".join(results)
            )]
        
        elif name == "get_file_content":
            owner = arguments["owner"]
            repo = arguments["repo"]
            path = arguments["path"]
            
            response = await client.get(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{path}",
                headers=headers
            )
            response.raise_for_status()
            data = response.json()
            
            # Decode base64 content
            import base64
            content = base64.b64decode(data['content']).decode('utf-8')
            
            return [TextContent(
                type="text",
                text=f"File: {path}\n\n```\n{content}\n```"
            )]
        
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]