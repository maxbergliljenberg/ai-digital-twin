import os

from collections import deque
from threading import Lock
from time import monotonic

import streamlit as st


PUBLIC_SESSION_LIMIT = 5
PUBLIC_GLOBAL_LIMIT = 30
WINDOW_SECONDS = 3600


def public_demo_enabled():

    return os.getenv("PUBLIC_DEMO", "0").strip() != "0"


@st.cache_resource
def public_ai_usage():

    return {
        "lock": Lock(),
        "requests": deque()
    }


def reserve_public_ai_request():

    if not public_demo_enabled():

        return True

    usage = public_ai_usage()

    with usage["lock"]:

        now = monotonic()

        cutoff = now - WINDOW_SECONDS

        requests = usage["requests"]

        while requests and requests[0] <= cutoff:

            requests.popleft()

        session_requests = [

            timestamp

            for timestamp in st.session_state.get(
                "public_ai_requests",
                []
            )

            if timestamp > cutoff
        ]

        if len(session_requests) >= PUBLIC_SESSION_LIMIT:

            return False

        if len(requests) >= PUBLIC_GLOBAL_LIMIT:

            return False

        requests.append(now)

        session_requests.append(now)

        st.session_state[
            "public_ai_requests"
        ] = session_requests

        return True

def public_simulation_limit_error(config):

    if not public_demo_enabled():

        return None

    simulation = config["simulation"]

    duration = (
        simulation["operating_days"]
        * simulation["minutes_per_day"]
    )

    if duration > 10080:

        return "Public demo: maximum simulation duration is 7 days."

    if len(config["production_lines"]) > 8:

        return "Public demo: maximum 8 production lines."

    if len(config["trucks"]) > 6:

        return "Public demo: maximum 6 trucks."

    if len(config["locations"]) > 40:

        return "Public demo: maximum 40 inventory locations."

    for line in config["production_lines"]:

        if line["cycle_time_seconds"] < 15:

            return "Public demo: minimum cycle time is 15 seconds."

    return None