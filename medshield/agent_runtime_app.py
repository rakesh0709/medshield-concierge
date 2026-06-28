import os
import logging
from typing import Any
from vertexai.agent_engines.templates.adk import AdkApp
from medshield.agent import app

use_vertex = os.environ.get("GOOGLE_GENAI_USE_VERTEXAI", "False").upper() == "TRUE"

class AgentEngineApp(AdkApp):
    def set_up(self) -> None:
        """Initialize the application settings and logging."""
        if use_vertex:
            import vertexai
            from vertexai.agent_engines.templates.adk import setup_telemetry
            vertexai.init()
            setup_telemetry()
            super().set_up()
        else:
            logging.basicConfig(level=logging.INFO)
            self.logger = logging.getLogger(__name__)
            # Initialize in-memory runner and session storage for local development
            from google.adk.sessions import InMemorySessionService
            from google.adk.artifacts.in_memory_artifact_service import InMemoryArtifactService
            from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
            from google.adk.runners import Runner

            session_service = InMemorySessionService()
            artifact_service = InMemoryArtifactService()
            memory_service = InMemoryMemoryService()

            self._tmpl_attrs["session_service"] = session_service
            self._tmpl_attrs["artifact_service"] = artifact_service
            self._tmpl_attrs["memory_service"] = memory_service

            self._tmpl_attrs["runner"] = Runner(
                app=self._tmpl_attrs.get("app"),
                agent=None,
                app_name=self._app_name(),
                plugins=None,
                session_service=session_service,
                artifact_service=artifact_service,
                memory_service=memory_service,
            )
            self._tmpl_attrs["in_memory_session_service"] = session_service
            self._tmpl_attrs["in_memory_artifact_service"] = artifact_service
            self._tmpl_attrs["in_memory_memory_service"] = memory_service

    def register_feedback(self, feedback: dict[str, Any]) -> None:
        """Register feedback locally or in GCP logs."""
        if use_vertex:
            self.logger.log_struct(feedback, severity="INFO")
        else:
            self.logger.info(f"Local feedback registered: {feedback}")

# Pre-initialize vertexai to prevent initializer crashes on import when not in Vertex mode
import vertexai
if not use_vertex:
    vertexai.init(project="mock-project", location="us-central1")
else:
    try:
        vertexai.init()
    except Exception:
        pass

agent_runtime = AgentEngineApp(app=app)
