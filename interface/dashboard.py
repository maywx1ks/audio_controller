
import customtkinter as ctk
import cv2
import math

from PIL import Image, ImageTk
from camera.camera_manager import CameraManager
from ultralytics import YOLO

class Dashboard:

    def __init__(self, root):

        # Сохраняем главное окно приложения.
        self.root = root

        # Настраиваем окно.
        self.root.title("Smart Audio Controller")
        self.root.geometry("1000x650")
        # Создаём объект для управления камерой.
        self.camera_manager = CameraManager()
        #Переменная показывающая подключена ли камера. True - если подключена, False - если нет.
        self.model = YOLO("yolov8n.pt")  # Загружаем модель YOLOv8n для обнаружения объектов
        self.running = False
        self.detection_checks = 0
        self.person_found_in_batch = False
        # Автоматическая грубая оценка: средний рост 1.70 м, угол обзора 65°.
        self.assumed_person_height_m = 1.70
        self.assumed_camera_fov_deg = 65.0
        # Создаём интерфейс.
        self.create_interface()
        #Обрабатываем закрытие окна
        self.root.protocol("WM_DELETE_WINDOW", self.close_window)

    def create_interface(self):

        # Заголовок приложения.
        title = ctk.CTkLabel(
            self.root,
            text="Audio Controller",
            font=("Arial", 26, "bold")
        )
        title.pack(pady=20)

        # Область выбора камеры.
        camera_frame = ctk.CTkFrame(self.root)
        camera_frame.pack(padx=20, pady=10, fill="x")

        # Текст возле списка камер.
        camera_label = ctk.CTkLabel(
            camera_frame,
            text="Wybierz kamerę:"
        )
        camera_label.pack(side="left", padx=10, pady=15)

        # Выпадающий список камер.
        self.camera_list = ctk.CTkComboBox(
            camera_frame,
            values=["Nie znaleziono kamer"],
        )
        self.camera_list.pack(side="left", padx=10)

        # Кнопка поиска камер.
        scan_button = ctk.CTkButton(
            camera_frame,
            text="Znajdź kamery",
            command=self.scan_cameras
        )
        scan_button.pack(side="left", padx=10)
        
        #Подключение к доступной камере.
        connect_button = ctk.CTkButton(
            camera_frame,
            text="Połącz",
            command=self.connect_camera
        )
        connect_button.pack(side="left", padx=10)

        #Отключение от камеры.
        disconnect_button = ctk.CTkButton(
            camera_frame,
            text="Rozłacz",
            command=self.disconnect_camera
        )
        disconnect_button.pack(side="left", padx=10)

        #Область отображения изображения с камеры.
        self.preview = ctk.CTkLabel(
            self.root,
            text="Podgład z kamery",
            width=800,
            height=450
        )
        self.preview.pack(pady=20)

        #Информация о статусе подключения
        self.status = ctk.CTkLabel(
            self.root,
            text="Status: Nie podłączono kamery",
        )
        self.status.pack(pady=10)

        # Статус программы.
        self.status = ctk.CTkLabel(
            self.root,
            text="Status: Nie podłączono kamery",
        )
        self.status.pack(pady=10)

    def scan_cameras(self):
        cameras = self.camera_manager.find_cameras()  # Получаем список доступных камер
        # Функция для поиска доступных камер и обновления списка.
        selected = self.camera_list.get()
        if cameras:
            values=[str(index) for index in cameras] #Преобразуем индексы камер в текст для списка.
            self.camera_list.configure(values=values) # Обновляем выпадающий список.
            self.camera_list.set(values[0])  # Устанавливаем первый элемент как выбранный
            self.status.configure(
                text=f"Status: Znaleziono {len(cameras)} kamery"
            )
        else:
            self.camera_list.configure(values=["Nie znaleziono kamer"])
            self.camera_list.set("Nie znaleziono kamer")
            self.status.configure(
                text="Status: Nie znaleziono kamer"
            )
    def connect_camera(self):
        selected_camera = self.camera_list.get()

        if not selected_camera.isdigit():
            self.status.configure(
                text="Status: Nie wybrano kamery"
            )
            return
        camera_index = int(selected_camera)
        success = self.camera_manager.connect(camera_index)
        if success:
            self.running = True
            self.status.configure(
                text=f"Status: Podłączono kamerę {camera_index}"
            )
            self.update_frame()  # Начинаем обновлять кадры с камеры
        else:
            self.status.configure(
                text=f"Status: Nie udało się podłączyć kamery {camera_index}"
            )

    def update_frame(self):
        if not self.running:
            return
        
        frame = self.camera_manager.get_frame()
        if frame is not None:
            results = self.model.predict(frame, verbose=False)
            person_found = False
        
            for result in results:
                for box in result.boxes:
                    class_id = int(box.cls[0])
                    if class_id == 0:  # Класс "человек" в COCO
                        person_found = True
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        person_height_px = y2 - y1
                        distance_text = ""
                        if person_height_px > 0:
                            frame_width = frame.shape[1]
                            focal_length_px = frame_width / (
                                2 * math.tan(math.radians(self.assumed_camera_fov_deg / 2))
                            )
                            distance_m = (
                                focal_length_px * self.assumed_person_height_m
                                / person_height_px
                            )
                            distance_text = f" {distance_m:.1f} m"
                        confidence = float(box.conf[0])
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                        cv2.putText(frame, f"Osoba {confidence:.2f}{distance_text}", (x1, max(y1 - 10, 0)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

            self.detection_checks += 1
            self.person_found_in_batch = self.person_found_in_batch or person_found
            if self.detection_checks == 5:
                if self.person_found_in_batch:
                    self.status.configure(text="Osoba wykryta (sprawdzone 5 klatek)")
                else:
                    self.status.configure(text="YOLO: osoba nie została wykryta (sprawdzone 5 klatek)")
                self.detection_checks = 0
                self.person_found_in_batch = False

            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image = Image.fromarray(frame)
            image.thumbnail((800, 450))
            photo = ImageTk.PhotoImage(image=image)
            self.preview.configure(image=photo, text="")
            self.preview.image = photo
        self.root.after(30, self.update_frame)

    def disconnect_camera(self):
        self.running = False
        self.camera_manager.disconnect()
        self.preview.configure(
            image=None,
            text="Status: Kamera została rozłączona"
        )
        self.preview.image = None  # Убираем ссылку на изображение
        self.status.configure(
            text="Status: Kamera została rozłączona"
        )

    def close_window(self):
        # Останавливаем обновление кадров и отключаем камеру перед закрытием окна.
        self.running = False
        self.camera_manager.disconnect()
        self.root.destroy()





# frame = self.camera_manager.get_frame()
#         if frame is not None:
#             # Преобразуем кадр из BGR в RGB
#             frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#             # Преобразуем кадр в изображение PIL
#             image = Image.fromarray(frame)
#             image.thumbnail((800, 450))  # Изменяем размер изображения для отображения
#             # Преобразуем изображение PIL в формат, который может использовать Tkinter
#             photo = ImageTk.PhotoImage(image=image)
#             # Обновляем метку с изображением
#             self.preview.configure(image=photo, text="")
#             self.preview.image = photo  # Сохраняем ссылку на изображение, чтобы оно не было удалено сборщиком мусора
#         else:
#             self.preview.configure(text="Nie udało się pobrać obrazu z kamery", image="")
#             self.preview.image = None  # Убираем ссылку на изображение

#         self.root.after(30, self.update_frame)  # Обновляем кадр каждые 30 мс
