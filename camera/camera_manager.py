#Подключение встроенной камеры.
#Найти доступные камеры и выбрать одну из них.
#получить тзображение с камеры
#сообщить прогрвмме если подключение не удалось

import cv2

class CameraManager:
    def __init__(self): 
        #Здкчь будем хранить объект камеры
        self.camera = None
        #None - если камера не подключена, иначе - объект камеры
        self.current_camera = None
        #Индекс текущей камеры (если есть несколько камер)

    def find_cameras(self):
        available_cameras = []

        for index in range(5):
            cap = cv2.VideoCapture(index, cv2.CAP_MSMF)
            try:
                if cap.isOpened():
                    ret, _ = cap.read()
                    if ret:
                        available_cameras.append(index)
            finally:
                cap.release()

        return available_cameras

    def connect(self, camera_index):
        #Фунция для подключения к выбраной камере. Подключается по ее индексу и возвращает True если подключение успешно, иначе False
        self.disconnect()  # Отключаем текущую камеру, если она подключена
        cap = cv2.VideoCapture(camera_index, cv2.CAP_MSMF)
        if cap.isOpened():
            self.camera = cap
            self.current_camera = camera_index
            return True
        cap.release()  # Освобождаем камеру, если подключение не удалось
        return False

    def get_frame(self):
        #Функция для получения кадра с подключенной камеры. Возвращает кадр если камера подключена, иначе None
        if self.camera is None:
            return None

        ret, frame = self.camera.read() #считываем изображение
        return frame if ret else None  # Возвращаем кадр если считывание успешно, иначе None

    def disconnect(self):
        #Функция для отключения от камеры. Освобождает ресурсы камеры и сбрасывает текущую камеру
        if self.camera is not None:
            self.camera.release() #Освобождаем ресурсы камеры
            self.camera = None #Сбрасываем объект камеры
            self.current_camera = None #Сбрасываем индекс текущей камеры
