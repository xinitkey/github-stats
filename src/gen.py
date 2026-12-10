#!/usr/bin/python3

import os
import aiohttp
import asyncio
import pendulum

from cards import ACTIVITY_DAYS, CARDS, CardData, Language, fill_template, render
from stats import Stats, Options

DIRNAME = os.path.realpath(os.path.dirname(__file__))
OUTPUT_DIR = os.path.join(DIRNAME, "..", "dist")


def output_name(path_template: str, template: str, theme: str) -> str:
    """Fill GENERATED_IMAGE_PATH, e.g. "{{ template }}-{{ theme }}.svg"."""

    return fill_template({"template": template, "theme": theme}, path_template)


async def collect(s: Stats, login: str) -> CardData:
    """
    Gather everything the cards show from the GitHub API.
    """

    joined = await s.joined
    additions, deletions = await s.lines_changed
    now = pendulum.now("UTC")
    langs = sorted(
        (await s.languages).items(), reverse=True, key=lambda t: t[1].get("size", 0)
    )

    return CardData(
        login=login,
        updated=now.format("MMM D, YYYY"),
        repositories=len(await s.repositories),
        stargazers=await s.stargazers,
        forks=await s.forks,
        contributions=await s.total_contributions,
        additions=additions,
        deletions=deletions,
        followers=await s.followers,
        following=await s.following,
        starred=await s.starred_repositories,
        sponsoring=await s.sponsoring,
        joined_year=joined.year,
        joined_formatted=joined.format("MMM D, YYYY"),
        joined_relative=joined.diff_for_humans(),
        current_year=now.year,
        languages=[
            Language(name, data.get("color") or "#8b949e", data.get("prop", 0))
            for name, data in langs
        ],
        activity=(await s.daily_contributions)[-ACTIVITY_DAYS:],
    )


def write_cards(data: CardData, path_template: str) -> None:
    """
    Render every card in both themes into the output directory.
    """

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for name in CARDS:
        for theme in ["light", "dark"]:
            with open(
                os.path.join(OUTPUT_DIR, output_name(path_template, name, theme)), "w"
            ) as f:
                f.write(render(name, data, theme))


async def main() -> None:
    def string_to_list(string) -> list:
        """
        Convert a comma-separated string to a list of strings.

        Args:
            string (str): A comma-separated string.

        Returns:
            list: A list of strings.
        """

        return [x.strip() for x in string.split(",")] if string else []

    def truthy(value, *, default=False) -> bool:
        """
        Convert an unknown value to a boolean.

        Args:
            value (str, int, bool): An unknown value.

        Returns:
            bool: The boolean representation of the value.
        """

        if isinstance(value, str):
            return value.strip().lower() in ["true", "1", "yes", "y"]
        elif isinstance(value, int):
            return value == 1
        elif isinstance(value, bool):
            return value
        return default

    access_token = os.getenv("ACCESS_TOKEN")
    if not access_token:
        raise Exception("A personal access token is required to proceed!")

    user = os.getenv("GITHUB_ACTOR")
    if user is None:
        raise RuntimeError("Environment variable GITHUB_ACTOR must be set.")

    options = Options(
        excluded_repos=string_to_list(os.getenv("EXCLUDED")),
        excluded_langs=string_to_list(os.getenv("EXCLUDED_LANGS")),
        exclude_forked_repos=truthy(os.getenv("EXCLUDE_FORKED_REPOS"), default=True),
        exclude_private_repos=truthy(os.getenv("EXCLUDE_PRIVATE_REPOS"), default=True),
    )

    generated_image_path = os.getenv("GENERATED_IMAGE_PATH")
    if generated_image_path is None or not generated_image_path.strip().endswith(
        ".svg"
    ):
        raise RuntimeError(
            "Environment variable GENERATED_IMAGE_PATH must be set and end with .svg"
        )

    async with aiohttp.ClientSession() as session:
        s = Stats(
            user,
            access_token,
            session,
            options,
        )

        write_cards(await collect(s, user), generated_image_path)


if __name__ == "__main__":
    asyncio.run(main())
