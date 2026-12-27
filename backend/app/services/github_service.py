from urllib.parse import quote

import httpx

from app import config


class GitHubError(Exception):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


class GitHubService:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None):
        headers = {"Accept": "application/vnd.github+json"}
        if config.GITHUB_TOKEN:
            headers["Authorization"] = f"Bearer {config.GITHUB_TOKEN}"
        self.client = httpx.AsyncClient(
            base_url="https://api.github.com", headers=headers,
            timeout=20, transport=transport)

    async def _get(self, url: str, **kwargs) -> httpx.Response:
        try:
            response = await self.client.get(url, **kwargs)
        except httpx.HTTPError as exc:
            raise GitHubError("Could not reach GitHub. Try again.") from exc
        code = response.status_code
        if code == 429 or (code == 403 and (
                response.headers.get("x-ratelimit-remaining") == "0"
                or "retry-after" in response.headers)):
            raise GitHubError("GitHub rate limit exceeded. Try later.", 429)
        if code == 404:
            raise GitHubError("Repository, PR or file not found, or private.", 404)
        if code in (401, 403):
            raise GitHubError("GitHub denied access. Check the token.", 403)
        if not response.is_success:
            raise GitHubError("GitHub request failed.")
        return response

    async def get_pr(self, owner: str, repo: str, number: int) -> dict:
        return (await self._get(f"/repos/{owner}/{repo}/pulls/{number}")).json()

    async def get_files(self, owner: str, repo: str, number: int) -> list[dict]:
        url = f"/repos/{owner}/{repo}/pulls/{number}/files?per_page=100"
        files: list[dict] = []
        while url:
            response = await self._get(url)
            files.extend(response.json())
            url = response.links.get("next", {}).get("url")
        return files

    async def get_content(self, owner: str, repo: str, path: str, sha: str) -> str:
        response = await self._get(
            f"/repos/{owner}/{repo}/contents/{quote(path)}",
            params={"ref": sha},
            headers={"Accept": "application/vnd.github.raw+json"})
        return response.text

    async def close(self):
        await self.client.aclose()


async def get_github():
    service = GitHubService()
    try:
        yield service
    finally:
        await service.close()


async def _create_review(self, owner: str, repo: str, number: int, payload: dict):
    try:
        response = await self.client.post(
            f"/repos/{owner}/{repo}/pulls/{number}/reviews", json=payload)
    except httpx.HTTPError as exc:
        raise GitHubError("No reply from GitHub. Check the PR before retrying.") from exc
    if not response.is_success:
        raise GitHubError("GitHub rejected the review. Check token permissions.")
    return response.json()


GitHubService.create_review = _create_review
