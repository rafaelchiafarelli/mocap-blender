"""Fix 0000fd: an add-on timer entered again inside a Windows call skips and stays registered."""
from control_surface import oswindow


def test_a_timer_inside_a_windows_call_skips_and_asks_to_run_again():
    runs = []

    @oswindow.not_nested
    def timer():
        runs.append(1)
        return None  # a one-shot timer: done

    assert timer() is None and runs == [1]
    with oswindow._os_call():
        assert oswindow.in_os_call()
        with oswindow._os_call():  # nested calls count
            pass
        assert oswindow.in_os_call()
        assert timer() == oswindow.NESTED_RETRY_S and runs == [1]  # never None: not freed
    assert not oswindow.in_os_call()
    assert timer() is None and runs == [1, 1]


def test_the_count_comes_back_after_an_error():
    try:
        with oswindow._os_call():
            raise RuntimeError
    except RuntimeError:
        pass
    assert not oswindow.in_os_call()

