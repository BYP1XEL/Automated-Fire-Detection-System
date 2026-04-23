import customtkinter as ctk
import cv2
from PIL import Image
from ultralytics import YOLO
from datetime import datetime
import time
import sys
import os
import psutil
import json

# Arayüz Teması
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Dosya Yolları
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(BASE_DIR, "kullanicilar.json")
CONFIG_FILE = os.path.join(BASE_DIR, "cihaz_ayarlari.json")
EVIDENCE_DIR = os.path.join(BASE_DIR, "Kanitlar")

# Kanıt klasörünü oluştur
if not os.path.exists(EVIDENCE_DIR):
    os.makedirs(EVIDENCE_DIR)

class EdgeNodeApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("KAYÜ-EDGE-01 | Otonom Güvenlik Terminali V3.0")
        self.geometry("1300x750")
        
        # Sistem Değişkenleri
        self.is_running = False
        self.last_log_time = 0
        self.last_auto_save_time = 0 # Otomatik fotoğraf spamlama koruması
        self.ai_confidence = 0.60
        self.current_frame = None
        self.active_user = ""
        self.node_info = {}
        
        # Modeli Yükle
        try:
            model_path = os.path.join(BASE_DIR, "best.pt")
            self.model = YOLO(model_path)
        except Exception as e:
            print("Model yüklenemedi! best.pt dosyasını kontrol edin.")
            sys.exit()

        self.show_auth_screen()

    # ================= 1. KAYIT VE GİRİŞ EKRANI =================
    def show_auth_screen(self):
        self.auth_frame = ctk.CTkFrame(self, width=500, height=600)
        self.auth_frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(self.auth_frame, text="KAYÜ EDGE GÜVENLİK AĞI", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(30, 20))

        self.tabview_auth = ctk.CTkTabview(self.auth_frame, width=400)
        self.tabview_auth.pack(padx=20, pady=10)
        self.tabview_auth.add("Giriş Yap")
        self.tabview_auth.add("Hesap Oluştur")

        # --- GİRİŞ YAP SEKME ---
        self.login_user = ctk.CTkEntry(self.tabview_auth.tab("Giriş Yap"), placeholder_text="Kullanıcı Adı")
        self.login_user.pack(pady=10)
        self.login_pass = ctk.CTkEntry(self.tabview_auth.tab("Giriş Yap"), placeholder_text="Şifre", show="*")
        self.login_pass.pack(pady=10)
        self.login_msg = ctk.CTkLabel(self.tabview_auth.tab("Giriş Yap"), text="", text_color="red")
        self.login_msg.pack()
        ctk.CTkButton(self.tabview_auth.tab("Giriş Yap"), text="Sisteme Gir", command=self.do_login).pack(pady=15)

        # --- HESAP OLUŞTUR SEKME ---
        self.reg_user = ctk.CTkEntry(self.tabview_auth.tab("Hesap Oluştur"), placeholder_text="Yeni Kullanıcı Adı")
        self.reg_user.pack(pady=10)
        self.reg_pass = ctk.CTkEntry(self.tabview_auth.tab("Hesap Oluştur"), placeholder_text="Yeni Şifre", show="*")
        self.reg_pass.pack(pady=10)
        self.reg_msg = ctk.CTkLabel(self.tabview_auth.tab("Hesap Oluştur"), text="", text_color="green")
        self.reg_msg.pack()
        ctk.CTkButton(self.tabview_auth.tab("Hesap Oluştur"), text="Kayıt Ol", command=self.do_register).pack(pady=15)

    def do_register(self):
        user = self.reg_user.get()
        pwd = self.reg_pass.get()
        if len(user) < 3 or len(pwd) < 3:
            self.reg_msg.configure(text="En az 3 karakter girin!", text_color="red")
            return
        
        users = {}
        if os.path.exists(USERS_FILE):
            with open(USERS_FILE, "r") as f: users = json.load(f)
        
        if user in users:
            self.reg_msg.configure(text="Bu kullanıcı zaten var!", text_color="red")
        else:
            users[user] = pwd
            with open(USERS_FILE, "w") as f: json.dump(users, f)
            self.reg_msg.configure(text="Hesap oluşturuldu! Giriş yapabilirsiniz.", text_color="green")

    def do_login(self):
        user = self.login_user.get()
        pwd = self.login_pass.get()
        
        if not os.path.exists(USERS_FILE):
            self.login_msg.configure(text="Sistemde hiç hesap yok. Önce kayıt olun.")
            return

        with open(USERS_FILE, "r") as f: users = json.load(f)
        
        if user in users and users[user] == pwd:
            self.active_user = user
            self.auth_frame.destroy()
            self.check_node_config()
        else:
            self.login_msg.configure(text="Hatalı kullanıcı adı veya şifre!")

    # ================= 2. CİHAZ KURULUM EKRANI =================
    def check_node_config(self):
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r") as f: self.node_info = json.load(f)
            self.build_main_dashboard()
        else:
            self.show_node_setup()

    def show_node_setup(self):
        self.setup_frame = ctk.CTkFrame(self, width=500, height=500)
        self.setup_frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(self.setup_frame, text="YENİ CİHAZ KURULUMU", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=20)
        
        self.en_isim = ctk.CTkEntry(self.setup_frame, placeholder_text="Cihaz Adı (Örn: KAYU-CAM-01)", width=300)
        self.en_isim.pack(pady=10)
        self.en_koordinat = ctk.CTkEntry(self.setup_frame, placeholder_text="Koordinat (Örn: 38.73, 35.48)", width=300)
        self.en_koordinat.pack(pady=10)
        self.en_rakim = ctk.CTkEntry(self.setup_frame, placeholder_text="Rakım (Örn: 1050m)", width=300)
        self.en_rakim.pack(pady=10)

        ctk.CTkButton(self.setup_frame, text="Sistemi Kaydet ve Başlat", command=self.save_node_config).pack(pady=30)

    def save_node_config(self):
        self.node_info = {
            "isim": self.en_isim.get() or "Bilinmeyen Cihaz",
            "koordinat": self.en_koordinat.get() or "Girilmedi",
            "rakim": self.en_rakim.get() or "Girilmedi"
        }
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.node_info, f, ensure_ascii=False)
        
        self.setup_frame.destroy()
        self.build_main_dashboard()

    # ================= 3. ANA KONTROL PANELİ =================
    def build_main_dashboard(self):
        # Sol Menü (Hızlı Kontroller)
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar.pack(side="left", fill="y", padx=(0, 10))

        ctk.CTkLabel(self.sidebar, text=self.node_info["isim"], font=ctk.CTkFont(size=18, weight="bold"), text_color="#17a2b8").pack(pady=(20, 5))
        ctk.CTkLabel(self.sidebar, text=f"Operatör: {self.active_user}").pack(pady=5)

        self.btn_start = ctk.CTkButton(self.sidebar, text="SİSTEMİ BAŞLAT", fg_color="#28a745", command=self.start_camera)
        self.btn_start.pack(pady=(40, 10), padx=20)

        self.btn_stop = ctk.CTkButton(self.sidebar, text="SİSTEMİ DURDUR", fg_color="#dc3545", command=self.stop_camera)
        self.btn_stop.pack(pady=10, padx=20)

        self.btn_snap = ctk.CTkButton(self.sidebar, text="📸 MANUEL KANIT AL", fg_color="#ffc107", text_color="black", command=self.take_snapshot)
        self.btn_snap.pack(pady=(40, 10), padx=20)

        # SAĞ ALAN - SEKMELER (TABS)
        self.main_tabs = ctk.CTkTabview(self)
        self.main_tabs.pack(side="right", fill="both", expand=True, padx=10, pady=10)
        
        tab_cam = self.main_tabs.add("Kamera & Log")
        tab_sys = self.main_tabs.add("Sistem Monitörü")
        tab_ai = self.main_tabs.add("Yapay Zeka Ayarları")

        # --- SEKME 1: KAMERA VE LOG ---
        self.video_label = ctk.CTkLabel(tab_cam, text="KAMERA KAPALI", font=ctk.CTkFont(size=20), bg_color="black")
        self.video_label.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        self.log_box = ctk.CTkTextbox(tab_cam, width=300)
        self.log_box.pack(side="right", fill="y", padx=10, pady=10)
        self.add_log("Sistem başarıyla başlatıldı.")

        # --- SEKME 2: SİSTEM MONİTÖRÜ ---
        ctk.CTkLabel(tab_sys, text="GERÇEK ZAMANLI DONANIM TAKİBİ", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=20)
        
        self.cpu_lbl = ctk.CTkLabel(tab_sys, text="İşlemci (CPU): %0")
        self.cpu_lbl.pack(pady=5)
        self.cpu_bar = ctk.CTkProgressBar(tab_sys, width=400, progress_color="#17a2b8")
        self.cpu_bar.pack(pady=5)

        self.ram_lbl = ctk.CTkLabel(tab_sys, text="Bellek (RAM): %0")
        self.ram_lbl.pack(pady=(20,5))
        self.ram_bar = ctk.CTkProgressBar(tab_sys, width=400, progress_color="#6610f2")
        self.ram_bar.pack(pady=5)
        
        ctk.CTkLabel(tab_sys, text=f"\n\nCihaz Koordinat: {self.node_info['koordinat']}\nRakım: {self.node_info['rakim']}").pack(pady=20)

        # --- SEKME 3: YAPAY ZEKA AYARLARI ---
        ctk.CTkLabel(tab_ai, text="YAPAY ZEKA HASSASİYETİ (CONFIDENCE)", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=20)
        self.conf_lbl = ctk.CTkLabel(tab_ai, text="Mevcut Hassasiyet: %60")
        self.conf_lbl.pack()
        self.conf_slider = ctk.CTkSlider(tab_ai, from_=0.1, to=1.0, width=400, command=self.update_conf)
        self.conf_slider.set(0.6)
        self.conf_slider.pack(pady=20)

        # Döngüleri başlat
        self.update_system_metrics()

    def update_conf(self, val):
        self.ai_confidence = float(val)
        self.conf_lbl.configure(text=f"Mevcut Hassasiyet: %{int(self.ai_confidence*100)}")

    def update_system_metrics(self):
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory().percent
        if hasattr(self, 'cpu_lbl'):
            self.cpu_lbl.configure(text=f"İşlemci (CPU): %{cpu}")
            self.cpu_bar.set(cpu / 100)
            self.ram_lbl.configure(text=f"Bellek (RAM): %{ram}")
            self.ram_bar.set(ram / 100)
        self.after(2000, self.update_system_metrics)

    def add_log(self, msg):
        now = datetime.now().strftime("%H:%M:%S")
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"[{now}] {msg}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    # ================= 4. KAMERA VE YAPAY ZEKA MANTIĞI =================
    def start_camera(self):
        if not self.is_running:
            self.cap = cv2.VideoCapture(0)
            time.sleep(0.5)
            self.is_running = True
            self.add_log("Kamera açıldı, analiz başladı.")
            self.update_frame()

    def stop_camera(self):
        self.is_running = False
        if hasattr(self, 'cap'): self.cap.release()
        self.video_label.configure(image="", text="KAMERA KAPALI")
        self.add_log("Sistem manuel durduruldu.")

    def take_snapshot(self, auto=False, frame_to_save=None):
        if frame_to_save is None:
            if self.current_frame is None: return
            frame_to_save = self.current_frame.copy()

        # Resmin üstüne bilgi basma (HUD)
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        info_str = f"LOC: {self.node_info['koordinat']} | ALT: {self.node_info['rakim']}"
        cv2.putText(frame_to_save, f"KAYU-EDGE: {now_str}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        cv2.putText(frame_to_save, info_str, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        filename = os.path.join(EVIDENCE_DIR, f"Kanit_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg")
        cv2.imwrite(filename, frame_to_save)
        
        log_type = "OTOMATİK" if auto else "MANUEL"
        self.add_log(f"{log_type} Kanıt Kaydedildi: {os.path.basename(filename)}")

    def update_frame(self):
        if self.is_running:
            ret, frame = self.cap.read()
            if ret:
                self.current_frame = frame.copy()
                results = self.model.predict(frame, conf=self.ai_confidence, verbose=False)
                
                fire, smoke = False, False
                for r in results:
                    frame = r.plot()
                    for box in r.boxes:
                        name = self.model.names[int(box.cls[0])]
                        if name == "Fire": fire = True
                        elif name == "Smoke": smoke = True

                curr_time = time.time()
                
                # Sadece Log Yazma (3 saniye arayla)
                if (fire or smoke) and (curr_time - self.last_log_time > 3):
                    if fire: self.add_log("🔥 ALEV TESPİT EDİLDİ!")
                    if smoke: self.add_log("💨 DUMAN TESPİT EDİLDİ!")
                    self.last_log_time = curr_time

                # Otomatik Kanıt Alma (10 saniye arayla spam yapmasın diye)
                if (fire or smoke) and (curr_time - self.last_auto_save_time > 10):
                    self.take_snapshot(auto=True, frame_to_save=frame) # Kırmızı kutulu halini kaydeder
                    self.last_auto_save_time = curr_time

                # Görüntüyü ekrana bas
                img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                img_tk = ctk.CTkImage(light_image=img, dark_image=img, size=(640, 480))
                self.video_label.configure(image=img_tk, text="")
                self.video_label.image = img_tk 

            self.after(10, self.update_frame)

if __name__ == "__main__":
    app = EdgeNodeApp()
    app.mainloop()