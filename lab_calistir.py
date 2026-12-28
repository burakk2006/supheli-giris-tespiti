"""Proje 13 - Kontrollü SSH laboratuvarı: gerçek OpenSSH sunucusuna normal ve saldırı girişleri yapar.
SADECE yerel, yalıtılmış ortam içindir (127.0.0.0/8). Kaynak IP'ler geri döngü adresleridir.
Çıktı: lab_auth.log (sunucunun kendi yazdığı log), lab_etiket.csv (her bağlantının gerçek etiketi)
"""
import csv, logging, os, random, socket, subprocess, sys, threading, time
import paramiko
logging.getLogger("paramiko").setLevel(logging.CRITICAL)
SURE = int(sys.argv[1])
rnd = random.Random(2026)
NORMAL = ["ayse", "mehmet", "ali", "zeynep", "can", "elif", "emre", "selin", "deniz", "burak"]
SALDIRI = ["root", "admin", "test", "oracle", "ubuntu", "user", "guest", "postgres", "git", "support"] + [f"user{i}" for i in range(1, 31)]
SIFRE = {u: f"Dogru-{u}-2026" for u in NORMAL + ["test"]}
for u, s in SIFRE.items():
    subprocess.run(["useradd", "-M", "-s", "/bin/false", u], capture_output=True)
    subprocess.run(["chpasswd"], input=f"{u}:{s}", text=True, check=True)

# syslog alıcısı: sshd'nin kendi mesajlarını auth.log biçiminde dosyaya yazar
if os.path.exists("/dev/log"): os.remove("/dev/log")
sl = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM); sl.bind("/dev/log"); os.chmod("/dev/log", 0o666)
logf = open("lab_auth.log", "w", encoding="utf-8")
def dinle():
    while True:
        m = sl.recv(8192).decode("utf-8", "replace").split(">", 1)[-1].strip("\0\n ")
        logf.write(f"{m[:15]} lab {m[16:]}\n"); logf.flush()
threading.Thread(target=dinle, daemon=True).start()

os.makedirs("/run/sshd", exist_ok=True)
subprocess.run(["ssh-keygen", "-A"], capture_output=True)
sshd = subprocess.Popen(["/usr/sbin/sshd", "-D", "-f", "/dev/null", "-p", "2222", "-o", "ListenAddress=127.0.0.1", "-o", "PasswordAuthentication=yes",
    "-o", "UsePAM=no", "-o", "MaxStartups=500", "-o", "PermitRootLogin=yes", "-o", "LogLevel=INFO", "-o", "UseDNS=no"])
time.sleep(2); assert sshd.poll() is None

kayit, kilit = [], threading.Lock()
T0 = time.time()
def dene(ip, kul, sifre, senaryo, etiket):
    try:
        s = socket.create_connection(("127.0.0.1", 2222), timeout=20, source_address=(ip, 0))
        port = s.getsockname()[1]
        with kilit: kayit.append((ip, port, kul, senaryo, etiket))
        t = paramiko.Transport(s); t.start_client(timeout=20)
        try: t.auth_password(kul, sifre)
        except paramiko.SSHException: pass
        t.close()
    except Exception as e:
        print("hata", ip, repr(e), flush=True)

plan = []   # (an, ip, kullanici, dogru_mu, senaryo, etiket)
def ekle(t, ip, k, ok, sen, e): plan.append((t, ip, k, ok, sen, e))
def oturum(ip, k, sen):
    t, r = rnd.uniform(0, SURE), rnd.random()
    hata = rnd.randint(3, 5) if r < .05 else rnd.randint(1, 2) if r < .28 else 0
    for _ in range(hata): ekle(t, ip, k, False, sen, 0); t += rnd.uniform(4, 45)
    if not (hata and rnd.random() < .10): ekle(t, ip, k, True, sen, 0)      # bazen vazgeçer
def saldiri(ip, tur, sen):
    son, k = 0, "root"
    if tur == "yogun":
        t, k = rnd.uniform(0, SURE * .8), rnd.choice(["root", "admin", "test"])
        for _ in range(int(2.718281828 ** rnd.uniform(1.6, 5))): ekle(t, ip, k, False, sen, 1); t += rnd.uniform(1, 8)
    elif tur == "yayilmis":
        t, k = rnd.uniform(0, 300), rnd.choice(["root", "admin"])
        while t < SURE: ekle(t, ip, k, False, sen, 1); t += rnd.uniform(240, 540)
    else:
        t = rnd.uniform(0, SURE * .8)
        for k in rnd.sample(SALDIRI, rnd.randint(5, 25)): ekle(t, ip, k, False, sen, 1); t += rnd.uniform(5, 30)
    if rnd.random() < .25: ekle(t + rnd.uniform(5, 60), ip, "test", True, sen, 1)
n = [0]
def ip():
    n[0] += 1; return f"127.{10 + n[0] // 200}.{rnd.randint(1, 250)}.{1 + n[0] % 200}"
for _ in range(140):
    a, k = ip(), rnd.choice(NORMAL)
    for _ in range(rnd.randint(1, 3)): oturum(a, k, "normal")
for _ in range(10):
    a, k, t = ip(), rnd.choice(NORMAL), rnd.uniform(0, SURE * .7)
    for _ in range(rnd.randint(4, 10)): ekle(t, a, k, False, "normal", 0); t += rnd.uniform(15, 120)
    if rnd.random() < .5: ekle(t, a, k, True, "normal", 0)
for tur, adet in [("yogun", 10), ("yayilmis", 12), ("cok_hesap", 8)]:
    for _ in range(adet): saldiri(ip(), tur, tur)
for i in range(9):
    a = ip()
    for k in rnd.sample(NORMAL, 5):
        for _ in range(rnd.randint(1, 3)): oturum(a, k, "karma")
    saldiri(a, ["yogun", "yayilmis", "cok_hesap"][i % 3], "karma")
plan = sorted(p for p in plan if p[0] < SURE)
print("planlanan giriş", len(plan), flush=True)
for t, a, k, ok, sen, e in plan:
    b = T0 + t - time.time()
    if b > 0: time.sleep(b)
    threading.Thread(target=dene, args=(a, k, SIFRE.get(k, "x") if ok else "yanlis", sen, e)).start()
time.sleep(15); sshd.terminate()
with open("lab_etiket.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["ip", "port", "kullanici", "senaryo", "etiket"]); w.writerows(kayit)
print("bitti", len(kayit), flush=True)
