import os
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import install_horizonxi_bazzite as installer


class InstallerTests(unittest.TestCase):
    def test_expand_path_expands_environment_and_relative_values(self) -> None:
        with patch.dict(os.environ, {"HORIZON_TEST_ROOT": "/tmp/horizon-test"}):
            result = installer.expand_path(
                "$HORIZON_TEST_ROOT/Game", Path("/tmp/project")
            )
        self.assertEqual(result, Path("/tmp/horizon-test/Game"))

    def test_auto_mode_enables_fallback_when_only_game_endpoint_works(self) -> None:
        def endpoint(host: str, _port: int) -> bool:
            return host == installer.GAME_HOST

        with patch.object(installer, "tcp_available", side_effect=endpoint):
            self.assertTrue(installer.choose_offline_queue("auto"))

    def test_auto_mode_keeps_normal_queue_when_api_works(self) -> None:
        with patch.object(installer, "tcp_available", return_value=True):
            self.assertFalse(installer.choose_offline_queue("auto"))

    def test_explicit_queue_values_are_respected_without_network_calls(self) -> None:
        with patch.object(installer, "tcp_available") as endpoint:
            self.assertTrue(installer.choose_offline_queue("true"))
            self.assertFalse(installer.choose_offline_queue("false"))
        endpoint.assert_not_called()

    def test_invalid_queue_value_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            installer.choose_offline_queue("sometimes")


if __name__ == "__main__":
    unittest.main()
