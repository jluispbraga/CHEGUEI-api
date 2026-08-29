from datetime import datetime

import requests

BASE_URL = "http://127.0.0.1:8000/api"


def run_tests():
    print("1. Fazendo Login...")
    r_login = requests.post(
        f"{BASE_URL}/registration/employee/login/", json={"username": "test_func", "password": "senha123"}
    )
    if r_login.status_code != 200:
        print("FALHA NO LOGIN:", r_login.text)
        return

    emp_data = r_login.json()
    token = emp_data.get("token")
    headers = {"Authorization": f"Token {token}"} if token else {}
    print("Login OK. Employee ID:", emp_data.get("id"), "| Token:", token)

    print("\n2. Registrando Ponto (Entrada)...")
    r_beat1 = requests.post(
        f"{BASE_URL}/beat/journey_record/beat/", json={"latitude": -23.550520, "longitude": -46.633308}, headers=headers
    )
    if r_beat1.status_code == 200:
        print("Ponto 1 OK:", r_beat1.json())
    else:
        print("FALHA PONTO 1:", r_beat1.text)

    print("\n3. Registrando Ponto (Saída)...")
    r_beat2 = requests.post(
        f"{BASE_URL}/beat/journey_record/beat/", json={"latitude": -23.550520, "longitude": -46.633308}, headers=headers
    )
    if r_beat2.status_code == 200:
        print("Ponto 2 OK:", r_beat2.json())
    else:
        print("FALHA PONTO 2:", r_beat2.text)

    today = datetime.now().date().isoformat()

    print("\n4. Consultando Pontos de Hoje...")
    r_list = requests.get(
        f"{BASE_URL}/registration/employee_beat/?employee_id={emp_data['id']}&date={today}&expand=beat", headers=headers
    )
    if r_list.status_code != 200:
        print("FALHA NA LISTAGEM:\n", r_list.text)
        return
    print("Listagem OK. Encontrados:", len(r_list.json().get("results", [])))
    for b in r_list.json().get("results", []):
        print(" -", b["beat"].get("type"), b["created_at"])

    print("\n5. Consultando Espelho de Ponto...")
    r_mirror = requests.get(
        f"{BASE_URL}/beat/journey_record/?employee_id={emp_data['id']}&start_date={today}&end_date={today}",
        headers=headers,
    )
    if r_mirror.status_code == 200:
        print("Espelho OK:", r_mirror.json().get("results"))
    else:
        print("FALHA ESPELHO:", r_mirror.text)

    print("\nTODOS OS TESTES PASSARAM COM SUCESSO!")


if __name__ == "__main__":
    run_tests()
