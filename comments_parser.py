from selenium import webdriver
from selenium.webdriver.common.by import By
import time
import re

start_url = "https://ifreedom.su/tenevoj-rab/glava-21-25-2/"

driver = webdriver.Chrome()
driver.get(start_url)

visited_pages = set()
all_data = []

chapter_count = 0
file_index = 1

def log(msg):
    print(f"[LOG] {msg}")


def expand_all_replies():
    """Раскрываем ответы без бесконечного цикла"""
    log("Раскрываю ответы...")

    clicked_ids = set()

    while True:
        buttons = driver.find_elements(By.CSS_SELECTOR, ".wpd-toggle")

        new_buttons = []

        for b in buttons:
            try:
                parent = b.find_element(By.XPATH, "./ancestor::div[contains(@class,'comment')]")
                cid = parent.get_attribute("id")

                if cid not in clicked_ids:
                    new_buttons.append((b, cid))
            except:
                continue

        if not new_buttons:
            break

        log(f"Новых кнопок: {len(new_buttons)}")

        for b, cid in new_buttons:
            try:
                driver.execute_script("arguments[0].click();", b)
                clicked_ids.add(cid)
                time.sleep(0.5)
            except:
                pass

        time.sleep(1)

    log(f"Всего раскрыто: {len(clicked_ids)}")


def get_depth(classes):
    match = re.search(r"depth-(\d+)", classes)
    return int(match.group(1)) if match else 1


def parse_comments():
    result = ""

    comments = driver.find_elements(By.CSS_SELECTOR, "#wpd-threads .comment")

    log(f"Всего комментариев: {len(comments)}")

    for c in comments:
        style = c.get_attribute("style")
        if style and "display: none" in style:
            continue

        classes = c.get_attribute("class")
        depth = get_depth(classes)

        try:
            author = c.find_element(By.CSS_SELECTOR, ".wpd-comment-author").text
        except:
            author = "Неизвестно"

        try:
            text = c.find_element(By.CSS_SELECTOR, ".wpd-comment-text").text
        except:
            text = ""

        indent = "    " * (depth - 1)
        result += f"{indent}{author}: {text}\n"

    return result


def find_next_page():
    try:
        btn = driver.find_element(By.CSS_SELECTOR, "a[rel='next']")
        return btn.get_attribute("href")
    except:
        pass

    try:
        btn = driver.find_element(By.XPATH, "//a[contains(text(),'След')]")
        return btn.get_attribute("href")
    except:
        pass

    return None


# 🔁 основной цикл
while True:
    time.sleep(2)

    current_url = driver.current_url

    if current_url in visited_pages:
        log("Уже были здесь → стоп")
        break

    visited_pages.add(current_url)

    log(f"\n📖 Глава: {current_url}")

    # прокрутка
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(3)

    # ждём загрузку комментариев
    log("Жду загрузку комментариев...")
    for _ in range(10):
        comments = driver.find_elements(By.CSS_SELECTOR, "#wpd-threads .comment")
        if len(comments) > 1:
            break
        time.sleep(1)

    log(f"Комментарии загружены: {len(comments)}")

    # раскрываем ответы
    expand_all_replies()

    time.sleep(2)

    page_text = f"\n\n=== ГЛАВА: {current_url} ===\n\n"
    page_text += parse_comments()

    all_data.append(page_text)
    chapter_count += 1

    log(f"Собрано глав: {chapter_count}")

    # 💾 аварийное сохранение (каждую главу)
    with open("comments_live.txt", "a", encoding="utf-8") as f:
        f.write(page_text)

    # 💾 сохранение каждые 100 глав
    if chapter_count % 100 == 0:
        filename = f"comments_{file_index}.txt"
        log(f"💾 Сохраняю {filename}...")

        with open(filename, "w", encoding="utf-8") as f:
            for page in all_data:
                f.write(page)

        all_data.clear()
        file_index += 1

    # переход дальше
    next_url = find_next_page()

    log(f"Следующая ссылка: {next_url}")

    if not next_url:
        break

    log(f"➡️ Переход: {next_url}")
    driver.get(next_url)


# 💾 финальное сохранение
if all_data:
    filename = f"comments_{file_index}.txt"
    log(f"💾 Финальное сохранение: {filename}")

    with open(filename, "w", encoding="utf-8") as f:
        for page in all_data:
            f.write(page)

driver.quit()

log("✅ Готово!")
