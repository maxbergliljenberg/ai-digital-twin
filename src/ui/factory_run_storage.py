from src.pipeline.export_factory_run import (
    export_factory_run
)


def save_factory_builder_run(
    session_state,
    raw_root,
    scenario_id
):

    result = session_state.get(
        "factory_builder_result"
    )

    config = session_state.get(
        "factory_builder_result_config"
    )

    economics = session_state.get(
        "factory_builder_economics"
    )

    if result is None:

        raise ValueError(
            "Run a factory simulation before saving"
        )

    if config is None:

        raise ValueError(
            "Simulation configuration is missing"
        )

    return export_factory_run(
        config=config,
        result=result,
        raw_root=raw_root,
        scenario_id=scenario_id,
        economic_assumptions=economics
    )