"""Celery con entrega "al menos una vez". Requiere `celery[redis]`; Valkey usa el mismo esquema redis://."""
import os

from celery import Celery, Task

app = Celery("app", broker=os.environ["BROKER_URL"])
app.conf.update(
    task_serializer="json", accept_content=["json"],  # nunca pickle: ejecuta código al leer
    task_ignore_result=True,                          # guarda el estado en tu base si alguien lo consulta
    task_acks_late=True, task_reject_on_worker_lost=True,  # si el proceso muere, se repite: tareas idempotentes
    worker_prefetch_multiplier=1,                     # tareas largas: no acaparar
    task_soft_time_limit=240, task_time_limit=300,
    broker_transport_options={"visibility_timeout": 3600},  # Redis/Valkey: mayor que la tarea o demora más larga
    broker_connection_retry_on_startup=True,
    worker_max_tasks_per_child=500,
    timezone="UTC",
)
if os.environ["BROKER_URL"].startswith("amqp"):
    # Las demoras de los reintentos sobre colas quorum exigen un exchange de tipo topic.
    app.conf.update(task_default_queue_type="quorum", task_default_exchange_type="topic", task_default_exchange="tareas",
                    task_default_queue="tareas", task_default_routing_key="tareas",
                    broker_transport_options={"confirm_publish": True})


class Transitorio(Exception):
    """Error que vale la pena reintentar: red, 429, 5xx, deadlock."""


class TareaBase(Task):
    autoretry_for = (Transitorio,)
    max_retries = 5
    retry_backoff = 2          # 2, 4, 8… segundos
    retry_backoff_max = 600
    retry_jitter = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        # Agotó los reintentos: déjala en una tabla o cola de fallidas y avisa. Sin esto, se pierde.
        registrar_fallida(self.name, task_id, args, kwargs, repr(exc))


def registrar_fallida(nombre, task_id, args, kwargs, error):
    raise NotImplementedError("guardar en la tabla de tareas fallidas del proyecto")


# Pasa identificadores, no objetos: la tarea lee el estado vigente al ejecutarse.
# @app.task(base=TareaBase, name="pedidos.confirmar")
# def confirmar(pedido_id: int): ...
