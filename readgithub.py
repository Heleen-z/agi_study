import imaplib
import smtplib
import email
from email.mime.text import MIMEText
from email.header import Header
from openai import OpenAI
import requests
from bs4 import BeautifulSoup
import time

# --- ⚙️ 核心配置 ---
# ⚠️ 运行前请务必确认这里填写真实数据！
CONFIG = {
    "api_key": "d2ccd9af9a6b4eac96f8c20e69e3bf0b.8KUNQR6jgO5Ac0GP",
    "email_user": "3083334706@qq.com", 
    "email_auth": "wltvohrbrjmzdgfb", # 注意：不是QQ密码，是邮箱设置里生成的授权码
    "imap_server": "imap.qq.com",
    "smtp_server": "smtp.qq.com"
}

# --- 👁️ 眼睛：爬取精细数据 ---
def fetch_github_data():
    print("  [眼睛] 正在请求 GitHub 网页...")
    try:
        url = "https://github.com/trending/python?since=daily"
        headers = {"User-Agent": "Mozilla/5.0"}
        res = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(res.text, "html.parser")
        items = soup.find_all('article', class_='Box-row')
        
        content = ""
        for i, item in enumerate(items[:5]):
            title = item.h2.text.strip().replace('\n', '').replace(' ', '')
            desc = item.p.text.strip() if item.p else "无描述"
            content += f"{i+1}. {title}: {desc}\n"
        print("  [眼睛] 网页抓取成功！")
        return content
    except Exception as e:
        print(f"  ❌ [眼睛报错]: 抓取失败 - {e}")
        return f"采集失败: {e}"

# --- 🧠 大脑：动态接收上下文 ---
def analyze(question, context_data=""):
    print("  [大脑] 正在调用大模型思考...")
    try:
        system_prompt = "你是用户的专属AI邮件助理。"
        if context_data:
            system_prompt += f" 请务必基于以下最新抓取的数据来回答用户的问题：\n{context_data}"

        client = OpenAI(api_key=CONFIG["api_key"], base_url="https://open.bigmodel.cn/api/paas/v4/")
        response = client.chat.completions.create(
            model="glm-4-flash",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question}
            ]
        )
        print("  [大脑] 思考完毕，已生成回答。")
        return response.choices[0].message.content
    except Exception as e:
        print(f"  ❌ [大脑报错]: API调用失败 - {e}")
        return f"大脑宕机了，原因是: {e}"

# --- 👄 嘴巴：发送回信 ---
def send_report(report):
    print("  [嘴巴] 正在尝试登录 SMTP 服务器发信...")
    try:
        msg = MIMEText(report, 'plain', 'utf-8')
        msg['Subject'] = Header("🤖 Agent 已为您查明", 'utf-8')
        msg['From'] = CONFIG["email_user"]
        msg['To'] = CONFIG["email_user"]

        with smtplib.SMTP_SSL(CONFIG["smtp_server"], 465) as server:
            server.login(CONFIG["email_user"], CONFIG["email_auth"])
            server.sendmail(CONFIG["email_user"], [CONFIG["email_user"]], msg.as_string())
        print("  [嘴巴] 回信发送成功！✅")
    except Exception as e:
        print(f"  ❌ [嘴巴报错]: 发信失败 - {e}")

# --- 👂 耳朵：监听并提取真实问题 ---
def check_command():
    print("  [耳朵] 正在连接 IMAP 服务器检查邮箱...")
    try:
        mail = imaplib.IMAP4_SSL(CONFIG["imap_server"])
        mail.login(CONFIG["email_user"], CONFIG["email_auth"])
        mail.select("INBOX")
        
        # ⚠️ 注意这里：必须是未读 (UNSEEN) 且 发件人是你自己 (FROM)
        status, messages = mail.search(None, f'(UNSEEN FROM "{CONFIG["email_user"]}")')
        
        email_ids = messages[0].split()
        if not email_ids:
            print("  [耳朵] 收件箱没有找到来自您自己的未读邮件。")
            return None
            
        print(f"  [耳朵] 找到了 {len(email_ids)} 封未读邮件，正在解析最新的一封...")
        latest_id = email_ids[-1]
        _, data = mail.fetch(latest_id, '(RFC822)')
        msg = email.message_from_bytes(data[0][1])
        
        email_body = ""
        for part in msg.walk():
            # 获取纯文本正文
            if part.get_content_type() == "text/plain":
                email_body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                break
        
        # 将换行符等清理一下，方便打印预览
        preview_body = email_body.replace('\n', ' ').replace('\r', '')[:50]
        print(f"  [耳朵] 读取到的正文内容预览: '{preview_body}...'")
                
        if "帮我查一查" in email_body:
            print("  [耳朵] 🎯 成功捕捉到唤醒词 '帮我查一查'！")
            return email_body.replace("帮我查一查", "").strip()
        else:
            print("  [耳朵] ⚠️ 邮件正文没有包含唤醒词，已跳过。")
            return None
            
    except Exception as e:
        print(f"  ❌ [耳朵报错]: 邮箱检查失败 - {e}")
        return None

# --- 💓 心脏：引入 if/else 决策流 ---
def main():
    print("🚀 Agent 诊断版 已启动...")
    print(f"👉 监听账号: {CONFIG['email_user']}")
    
    while True:
        print("\n--- 🔄 开始新一轮心跳检测 ---")
        user_question = check_command() 
        
        if user_question:
            print(f"👉 提取到的真实指令: '{user_question}'")
            
            # === 决策分叉点 ===
            if "github" in user_question.lower() or "开源" in user_question:
                print("🕷️ 分支判断：触发了【爬虫与总结任务】")
                fresh_data = fetch_github_data()
                answer = analyze(user_question, context_data=fresh_data)
            else:
                print("🧠 分支判断：触发了【纯对话任务】")
                answer = analyze(user_question)
            # =================
            
            print("📩 准备进入回信流程...")
            send_report(answer)
            print("✅ 完整工作流执行完毕。")
        else:
            print("😴 本轮未触发任务，休息 60 秒...")
            
        time.sleep(60)

if __name__ == "__main__":
    main()