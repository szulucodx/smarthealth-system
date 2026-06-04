import os, sys
this_dir = os.path.dirname(__file__)
app_path = os.path.abspath(os.path.join(this_dir, '..', 'app.py'))
import importlib.util
spec = importlib.util.spec_from_file_location('sh_app', app_path)
sh_app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sh_app)
app = sh_app.app
init_db = sh_app.init_db
get_db = sh_app.get_db
# ensure Flask knows where templates/static live when loading app dynamically
pkg_root = os.path.abspath(os.path.join(this_dir, '..'))
app.template_folder = os.path.join(pkg_root, 'templates')
app.static_folder = os.path.join(pkg_root, 'static')
app.root_path = pkg_root


def run():
    # run entire test inside app context so DB connection remains open
    with app.app_context():
        init_db()
        db = get_db()

        # find a seeded user to use for session
        user = db.execute("SELECT user_id, username FROM user_account LIMIT 1").fetchone()
        if not user:
            print("No user account found; tests require a user.")
            return 2
        user_id = user['user_id']

        client = app.test_client()
        passed = True

        with client.session_transaction() as sess:
            sess['user_id'] = user_id

        # 1) Add patient
        resp = client.post('/patients', data={
            'full_name': 'Test Patient',
            'date_of_birth': '1999-01-01',
            'gender': 'Other',
            'blood_type': 'O+',
            'address': 'Test Address',
            'phone': '0999000111'
        }, follow_redirects=True)
        if b'Test Patient' in resp.data:
            print('Add patient: OK')
        else:
            print('Add patient: FAIL')
            passed = False

        # 2) Add doctor
        resp = client.post('/doctors', data={
            'full_name': 'Test Doctor',
            'specialization': 'Testing',
            'dept_id': 1
        }, follow_redirects=True)
        if b'Test Doctor' in resp.data:
            print('Add doctor: OK')
        else:
            print('Add doctor: FAIL')
            passed = False

        # find ids for patient and doctor
        patient = db.execute("SELECT patient_id FROM patient WHERE full_name = ?", ("Test Patient",)).fetchone()
        doctor = db.execute("SELECT doctor_id FROM doctor WHERE full_name = ?", ("Test Doctor",)).fetchone()
        if not patient or not doctor:
            print('Could not locate created patient/doctor')
            return 2
        pid = patient['patient_id']
        did = doctor['doctor_id']

        # 3) Schedule appointment
        resp = client.post('/appointments', data={
            'action': 'add',
            'patient_id': str(pid),
            'doctor_id': str(did),
            'appt_date': '2026-12-01T10:30',
            'reason': 'Smoke test appointment',
            'status': 'Scheduled'
        }, follow_redirects=True)
        if b'Smoke test appointment' in resp.data:
            print('Schedule appointment: OK')
        else:
            print('Schedule appointment: FAIL')
            passed = False

        # get appointment id
        appt = db.execute("SELECT appt_id FROM appointment WHERE patient_id = ? AND doctor_id = ? ORDER BY appt_id DESC LIMIT 1", (pid, did)).fetchone()
        if not appt:
            print('Failed to find appointment')
            passed = False
        else:
            appt_id = appt['appt_id']

            # 4) Record lab result
            resp = client.post('/lab-results', data={
                'patient_id': str(pid),
                'appt_id': str(appt_id),
                'test_name': 'Smoke Test Lab',
                'test_date': '2026-06-01',
                'results': 'All good',
                'remarks': 'No issues'
            }, follow_redirects=True)
            if b'Smoke Test Lab' in resp.data:
                print('Record lab result: OK')
            else:
                print('Record lab result: FAIL')
                passed = False

            # 5) Generate bill
            resp = client.post('/bills', data={
                'patient_id': str(pid),
                'appt_id': str(appt_id),
                'bill_date': '2026-06-01',
                'total_amount': '123.45',
                'payment_method': 'Cash',
                'payment_date': ''
            }, follow_redirects=True)
            if b'123.45' in resp.data or b'K 123.45' in resp.data:
                print('Generate bill: OK')
            else:
                print('Generate bill: FAIL')
                passed = False

        print('\nSummary:')
        if passed:
            print('All core flows OK')
            return 0
        else:
            print('Some flows failed — check output above')
            return 1
    # find a seeded user to use for session
    user = db.execute("SELECT user_id, username FROM user_account LIMIT 1").fetchone()
    if not user:
        print("No user account found; tests require a user.")
        return 2
    user_id = user['user_id']

    client = app.test_client()
    passed = True

    with client.session_transaction() as sess:
        sess['user_id'] = user_id

    # 1) Add patient
    resp = client.post('/patients', data={
        'full_name': 'Test Patient',
        'date_of_birth': '1999-01-01',
        'gender': 'Other',
        'blood_type': 'O+',
        'address': 'Test Address',
        'phone': '0999000111'
    }, follow_redirects=True)
    if b'Test Patient' in resp.data:
        print('Add patient: OK')
    else:
        print('Add patient: FAIL')
        passed = False

    # 2) Add doctor
    resp = client.post('/doctors', data={
        'full_name': 'Test Doctor',
        'specialization': 'Testing',
        'dept_id': 1
    }, follow_redirects=True)
    if b'Test Doctor' in resp.data:
        print('Add doctor: OK')
    else:
        print('Add doctor: FAIL')
        passed = False

    # find ids for patient and doctor
    patient = db.execute("SELECT patient_id FROM patient WHERE full_name = ?", ("Test Patient",)).fetchone()
    doctor = db.execute("SELECT doctor_id FROM doctor WHERE full_name = ?", ("Test Doctor",)).fetchone()
    if not patient or not doctor:
        print('Could not locate created patient/doctor')
        return 2
    pid = patient['patient_id']
    did = doctor['doctor_id']

    # 3) Schedule appointment
    resp = client.post('/appointments', data={
        'action': 'add',
        'patient_id': str(pid),
        'doctor_id': str(did),
        'appt_date': '2026-12-01T10:30',
        'reason': 'Smoke test appointment',
        'status': 'Scheduled'
    }, follow_redirects=True)
    if b'Smoke test appointment' in resp.data:
        print('Schedule appointment: OK')
    else:
        print('Schedule appointment: FAIL')
        passed = False

    # get appointment id
    appt = db.execute("SELECT appt_id FROM appointment WHERE patient_id = ? AND doctor_id = ? ORDER BY appt_id DESC LIMIT 1", (pid, did)).fetchone()
    if not appt:
        print('Failed to find appointment')
        passed = False
    else:
        appt_id = appt['appt_id']

        # 4) Record lab result
        resp = client.post('/lab-results', data={
            'patient_id': str(pid),
            'appt_id': str(appt_id),
            'test_name': 'Smoke Test Lab',
            'test_date': '2026-06-01',
            'results': 'All good',
            'remarks': 'No issues'
        }, follow_redirects=True)
        if b'Smoke Test Lab' in resp.data:
            print('Record lab result: OK')
        else:
            print('Record lab result: FAIL')
            passed = False

        # 5) Generate bill
        resp = client.post('/bills', data={
            'patient_id': str(pid),
            'appt_id': str(appt_id),
            'bill_date': '2026-06-01',
            'total_amount': '123.45',
            'payment_method': 'Cash',
            'payment_date': ''
        }, follow_redirects=True)
        if b'123.45' in resp.data or b'K 123.45' in resp.data:
            print('Generate bill: OK')
        else:
            print('Generate bill: FAIL')
            passed = False

    print('\nSummary:')
    if passed:
        print('All core flows OK')
        return 0
    else:
        print('Some flows failed — check output above')
        return 1


if __name__ == '__main__':
    raise SystemExit(run())
