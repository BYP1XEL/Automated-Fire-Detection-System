from ultralytics import YOLO
import cv2

# Model yolunu kontrol et (train mi train2 mi?)
model = YOLO("runs/detect/train2/weights/best.pt")

cap = cv2.VideoCapture(0)
window_name = "Kesintisiz Takip Sistemi"
cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)

while cap.isOpened():
    success, frame = cap.read()
    if success:
        # BURAYA DİKKAT: show=True kısmını sildik!
        results = model.predict(frame, conf=0.5, imgsz=640, stream=True)

        for r in results:
            annotated_frame = r.plot()
            cv2.imshow(window_name, annotated_frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    else:
        break

cap.release()
cv2.destroyAllWindows()