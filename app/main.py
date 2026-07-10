"""Este archivo contiene el punto de entrada de cada tarea y actividad
se desarrolla con el fin de poder orquestar las actividades de cada una
de las historias de usuario

Este punto de entrada tiene unicamente las siguientes responsabilidades
- Cardar la configuración
- Configurar el sistema de logging
- Garantizar las dependencias necesarias para la ejecución
- Manejo de errores durante toda la aplicación
- Notificaciones de error, información y finalización de proceso
"""

import sys

from application.user_stories.us00_despliegue_ambiente import DespligueAmbiente

from app.application.bootstrap import bootstrap
from app.application.functions.config_params import ParamsDatabase
from app.application.pipeline import Pipeline
from app.domain.ports.user_stories.us_basics import UserStory


def main() -> int:
    context = bootstrap()

    # Especifica las historias de usuario actualmente incluidas
    user_stories: list[UserStory] = [
        DespligueAmbiente(
            config_loader=ParamsDatabase(settings=context.settings),
            database=context.database,
        )
        # todo: add more user stories to be executed
    ]
    pipeline = Pipeline(user_stories=user_stories, notifier=context.notifier, config={})
    return pipeline.run()  # Retorna el exit code para ser replicado a windows


if __name__ == "__main__":
    sys.exit(main())
