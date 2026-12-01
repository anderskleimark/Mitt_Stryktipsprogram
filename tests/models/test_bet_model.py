from unittest.mock import Mock

from models.bet_model import BetModel


def test_delete_uses_bet_repository():
    database = Mock()
    database.bet_repository.delete_bet.return_value = True
    assert BetModel(database).delete(7) is True
    database.bet_repository.delete_bet.assert_called_once_with(7)
