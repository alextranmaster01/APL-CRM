from crm_nexga_category import infer_category


def test_machines():
    for name in ("Depaneling machine", "PCB cutting machine", "Máy cắt bản mạch", "Máy bơm keo tự động"):
        assert infer_category(name) == "Machine"


def test_parts():
    for name in ("Spare parts for depaneling machine", "Depaneling machine spindle", "Replacement motor for SMT machine", "Sensor", "Lưỡi dao máy cắt bản mạch"):
        assert infer_category(name) == "Spare part"


def test_unknown():
    for name in ("", "CXJ3235", "NX-3235", "Equipment"):
        assert infer_category(name) == ""


def test_services():
    for name in ("Maintenance of CNC machine", "Installation of motor", "Dịch vụ bảo trì máy nén"):
        assert infer_category(name) == "Service"
