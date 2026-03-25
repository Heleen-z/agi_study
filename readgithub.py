import imaplib
import smtplib
import email
from email.mime.text import MIMEText
from email.header import Header
from openai import OpenAI
import requests
from bs4 import BeautifulSoup
import time
import json

CONFIG = {
    "api_key": "你的智谱API_KEY",
    "email_user": "你的QQ邮箱@qq.com", 
    "email_auth": "你的授权码",
    "imap_server": "imap.qq.com",
    "smtp_server": "smtp.qq.com"
}

# --- 👁️ 眼睛：爬取精细数据 (保持不变) ---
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

# --- 🧠 大脑：自主决策引擎 (🔥 核心升级区) ---
def analyze(question):
    print("  [大脑] 正在思考并决定是否需要使用工具...")
    client = OpenAI(api_key=CONFIG["api_key"], base_url="https://open.bigmodel.cn/api/paas/v4/")
    
    # 1. 定义工具包说明书
    tools = [
        {
            "type": "function",
            "function": {
                "name": "fetch_github_data",
                "description": "当用户提问关于 GitHub 榜单、最新开源项目、热门代码等信息时，调用此工具获取最新的 GitHub 趋势数据。该工具不需要任何参数。"
            }
        }
    ]
    
    # 初始化对话历史
    messages = [
        {"role": "system", "content": "你是用户的专属AI邮件助理。请根据情况决定是否调用工具。"},
        {"role": "user", "content": question}
    ]

    # 2. 第一次询问：让大模型决定怎么做
    response = client.chat.completions.create(
        model="glm-4-flash",
        messages=messages,
        tools=tools # 递上工具箱
    )
    
    response_message = response.choices[0].message

    # 3. 检查大模型是否下达了“调用工具”的指令
    if response_message.tool_calls:
        print("  [大脑] 💡 触发工具调用指令！准备启动爬虫...")
        
        # 将大模型的“调用指令”存入历史记录
        messages.append(response_message)
        
        # 遍历所有被调用的工具（虽然目前只有一个）
        for tool_call in response_message.tool_calls:
            if tool_call.function.name == "fetch_github_data":
                # 执行本地代码
                function_result = fetch_github_data()
                
                # 4. 把执行结果打包，作为“工具的回报”存入历史记录
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_call.function.name,
                    "content": function_result,
                })
                
        # 5. 第二次询问：带着数据让大模型做最终总结
        print("  [大脑] 拿到数据，正在生成最终图文报告...")
        second_response = client.chat.completions.create(
            model="glm-4-flash",
            messages=messages
        )
        return second_response.choices[0].message.content
        
    else:
        # 大模型认为不需要工具，直接生成了文本回答
        print("  [大脑] 🧠 判定为普通问题，直接作答。")
        return response_message.content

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


# --- 💓 心脏：极简工作流 (🔥 升级区) ---
def main():
    print("🚀 Agent (Function Calling 版) 已启动...")
    while True:
        user_question = check_command() 
        if user_question:
            print(f"👉 收到指令: '{user_question}'")
            
            # 这里再也不需要 if "github" in text 了！
            # 直接把问题扔给大脑，大脑会自己处理一切。
            answer = analyze(user_question) 
            
            send_report(answer)
            print("✅ 回信完毕。")
        time.sleep(60)

if __name__ == "__main__":
    main()
