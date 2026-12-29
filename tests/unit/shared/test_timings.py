"""Tempos de decisão e de envio de um job."""

import asyncio

from tehia.shared.timings import add_send_ms, collect_timings, mark_decided


def test_marca_so_a_primeira_decisao_e_soma_os_envios() -> None:
    instants = iter([10.0, 10.5, 99.0])
    with collect_timings(clock=lambda: next(instants)) as timings:
        mark_decided()
        mark_decided()
        add_send_ms(100)
        add_send_ms(50)

    assert timings.decision_ms == 500
    assert timings.send_ms == 150


def test_fora_de_um_job_nao_faz_nada() -> None:
    mark_decided()
    add_send_ms(100)


async def test_jobs_simultaneos_nao_se_misturam() -> None:
    async def job(ms: int) -> int:
        with collect_timings() as timings:
            await asyncio.sleep(0)
            add_send_ms(ms)
            await asyncio.sleep(0)
        return timings.send_ms

    assert list(await asyncio.gather(job(1), job(2))) == [1, 2]
