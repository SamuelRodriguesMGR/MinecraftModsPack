
import hashlib
import json
import os
import requests



GAME_VERSION = "26.3"  
LOADER = "fabric"  
API_URL = "https://api.modrinth.com/v2"

HEADERS = {
    "User-Agent": "MyModUpdater/1.0 (maratonlinehd05@gmail.com)"  
}

MODS_DIR = ".."


class FileSystem:

    def __init__(self):
        pass


    def run(self) -> None:

        # 1. Собираем хэши всех .jar файлов в папке
        local_files = {}

        for filename in os.listdir(MODS_DIR):
            if filename.endswith(".jar"):

                filepath = os.path.join(MODS_DIR, filename)
                file_hash = self.get_sha1(filepath)
                local_files[file_hash] = filepath


        # 2. Отправляем массовый запрос на получение последних версий по хэшам
        payload = {
            "hashes": list(local_files.keys()),
            "algorithm": "sha1",
            "loaders": [LOADER],
            "game_versions": [GAME_VERSION]
        }

        response = requests.post(f"{API_URL}/version_files/update", json=payload, headers=HEADERS)
    
        if response.status_code != 200:
            print(f"Ошибка API: {response.status_code} - {response.text}")
            return

        updates = response.json()

        # 3. Обрабатываем ответ и скачиваем новые файлы
        updated_count = 0
        for old_hash, version_data in updates.items():
            old_filepath = local_files[old_hash]
            old_filename = os.path.basename(old_filepath)

            # Берем основной файл из новой версии
            primary_file = next((f for f in version_data["files"] if f["primary"]), version_data["files"][0])
            new_hash = primary_file["hashes"]["sha1"]
            new_filename = primary_file["filename"]
            download_url = primary_file["url"]

            # Если хэш совпадает — обновление не требуется
            if old_hash == new_hash:
                print(f"[ОК] {old_filename} — актуальная версия.")
                continue

            print(f"[ОБНОВЛЕНИЕ] {old_filename} -> {new_filename}")

            # Скачиваем новый файл
            file_res = requests.get(download_url, headers=HEADERS)
            if file_res.status_code == 200:
                new_filepath = os.path.join(MODS_DIR, new_filename)
                with open(new_filepath, "wb") as f:
                    f.write(file_res.content)
                
                # Удаляем старый файл, если имя изменилось
                if old_filepath != new_filepath and os.path.exists(old_filepath):
                    os.remove(old_filepath)
                
                updated_count += 1
            else:
                print(f"Не удалось скачать {new_filename}")

        print(f"\nГотово! Обновлено модов: {updated_count}.")



    def get_sha1(self, filepath):
        """Вычисляет SHA1-хэш локального файла."""
        sha1 = hashlib.sha1()

        with open(filepath, "rb") as f:
            while chunk := f.read(8192):
                sha1.update(chunk)

        return sha1.hexdigest()



if __name__ == "__main__":
    p = FileSystem()
    p.run()