import time
import random
import pandas as pd
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

class LianjiaSeleniumSpider:
    def __init__(self):
        """初始化浏览器配置"""
        self.options = Options()
        # 如果想在后台运行，取消下面一行的注释
        # self.options.add_argument('--headless')
        self.options.add_argument('--disable-gpu')
        self.options.add_argument('--no-sandbox')
        self.options.add_argument('--disable-blink-features=AutomationControlled')
        self.options.add_experimental_option('excludeSwitches', ['enable-automation'])
        self.options.add_experimental_option('useAutomationExtension', False)
        
        # 自动下载并管理 ChromeDriver
        self.service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=self.service, options=self.options)
        
        # 隐藏 webdriver 特征
        self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined})
            """
        })
        
        self.wait = WebDriverWait(self.driver, 20)
        self.houses = []  # 存储房源数据
    
    def check_and_handle_login(self, target_url):
        """
        检查当前页面是否为登录页，如果是则暂停让用户手动登录
        """
        current_url = self.driver.current_url
        page_source = self.driver.page_source.lower()
        
        # 判断是否跳转到登录页（根据URL或页面特征）
        if ("login" in current_url or 
            "passport" in current_url or 
            "登录" in page_source or 
            "signin" in current_url):
            
            print("\n" + "="*60)
            print("⚠️ 检测到需要登录，请手动登录你的链家账号")
            print("登录完成后，请在此窗口按回车键继续爬取...")
            print("="*60)
            input()  # 等待用户按回车
            
            # 登录后可能需要重新导航到目标页面
            self.driver.get(target_url)
            time.sleep(random.uniform(3, 5))
            print("已重新加载目标页面，继续爬取...\n")
            return True
        return False
    
    def crawl_page(self, page_num):
        """爬取指定页"""
        url = f"https://sz.lianjia.com/ershoufang/nanshanqu/pg{page_num}/"
        print(f"📄 正在爬取第{page_num}页：{url}")
        
        try:
            self.driver.get(url)
            # 随机等待 8-15 秒，让页面充分加载
            time.sleep(random.uniform(8, 15))
            
            # 检查是否需要登录
            self.check_and_handle_login(url)
            
            # 等待房源列表出现
            self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".sellListContent")))
            
            house_elements = self.driver.find_elements(By.CSS_SELECTOR, ".sellListContent > li")
            print(f"第{page_num}页找到 {len(house_elements)} 条房源")
            
            for house in house_elements:
                try:
                    title = house.find_element(By.CSS_SELECTOR, ".title a").text.strip()
                    house_info = house.find_element(By.CSS_SELECTOR, ".houseInfo").text.strip()
                    position_info = house.find_element(By.CSS_SELECTOR, ".positionInfo").text.strip()
                    total_price = house.find_element(By.CSS_SELECTOR, ".totalPrice span").text.strip()
                    unit_price = house.find_element(By.CSS_SELECTOR, ".unitPrice span").text.strip()
                    follow_info = house.find_element(By.CSS_SELECTOR, ".followInfo").text.strip()
                    
                    self.houses.append({
                        '标题': title,
                        '详情': house_info,
                        '位置': position_info,
                        '总价(万)': total_price,
                        '单价(元/平米)': unit_price,
                        '关注信息': follow_info
                    })
                    print(f"  已采集：{title[:20]}...")
                except Exception as e:
                    print(f"  解析单条房源出错：{e}")
                    continue
                    
        except Exception as e:
            print(f"第{page_num}页采集失败：{e}")
            # 打印当前页面标题和URL以便调试
            print(f"当前页面标题：{self.driver.title}")
            print(f"当前URL：{self.driver.current_url}")
    
    def crawl(self, max_pages=3):
        """爬取多页"""
        print("="*50)
        print("🏠 开始爬取链家南山房价（手动登录模式）")
        print("="*50)
        
        for page in range(1, max_pages + 1):
            self.crawl_page(page)
            if page < max_pages:
                sleep_time = random.uniform(15, 25)  # 更长间隔，降低被封风险
                print(f"等待 {sleep_time:.1f} 秒后继续下一页...")
                time.sleep(sleep_time)
        
        self.driver.quit()
        print(f"\n✅ 爬取完成！共采集到 {len(self.houses)} 条房源")
    
    def save_to_csv(self, filename='lianjia_nanshan_houses_selenium.csv'):
        """保存数据到CSV"""
        if self.houses:
            df = pd.DataFrame(self.houses)
            df.to_csv(filename, index=False, encoding='utf-8-sig')
            print(f"📁 数据已保存到 {filename}")
            print(f"📊 文件位置：{os.path.abspath(filename)}")
            
            # 简单统计
            try:
                df['总价数字'] = df['总价(万)'].str.replace('万', '').astype(float)
                print(f"平均总价：{df['总价数字'].mean():.2f}万")
                df['单价数字'] = pd.to_numeric(df['单价(元/平米)'].str.replace('元/平米', ''), errors='coerce')
                print(f"平均单价：{df['单价数字'].mean():.2f}元/平米")
            except:
                pass
        else:
            print("没有数据可保存")

def main():
    print("请输入要爬取的页数（建议1-3页，直接回车默认3页）：")
    try:
        pages = input().strip()
        if pages == "":
            pages = 3
        else:
            pages = int(pages)
            if pages > 5:
                print("⚠️ 页数太多容易被封，建议不超过5页")
                confirm = input("是否继续？(y/n)：")
                if confirm.lower() != 'y':
                    return
    except:
        pages = 3
        print("使用默认值3页")
    
    spider = LianjiaSeleniumSpider()
    spider.crawl(max_pages=pages)
    spider.save_to_csv()
    input("\n按回车键退出...")

if __name__ == "__main__":
    main()