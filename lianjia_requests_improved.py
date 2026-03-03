import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
from fake_useragent import UserAgent

class LianjiaSpider:
    def __init__(self):
        # 链家南山区的URL（二手房）
        self.base_url = "https://sz.lianjia.com/ershoufang/nanshanqu/pg{}/"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        self.houses = []
        
    def get_page_data(self, page_num):
        """获取单页数据"""
        url = self.base_url.format(page_num)
        
        try:
            # 添加随机延迟，避免被封IP
            time.sleep(random.uniform(1, 3))
            
            print(f"正在请求：{url}")
            response = requests.get(url, headers=self.headers, timeout=10)
            response.encoding = 'utf-8'
            
            if response.status_code == 200:
                print(f"第{page_num}页请求成功")
                return response.text
            else:
                print(f"第{page_num}页请求失败，状态码：{response.status_code}")
                return None
                
        except Exception as e:
            print(f"第{page_num}页请求异常：{e}")
            return None
    
    def parse_page(self, html, page_num):
        """解析页面数据"""
        if not html:
            return
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # 查找房源列表
        house_list = soup.find('ul', {'class': 'sellListContent'})
        if not house_list:
            print(f"第{page_num}页没有找到房源信息")
            return
        
        houses = house_list.find_all('li', {'class': 'clear'})
        print(f"第{page_num}页找到{len(houses)}条房源")
        
        for house in houses:
            try:
                # 房源标题
                title_elem = house.find('div', {'class': 'title'})
                title = title_elem.find('a').text.strip() if title_elem and title_elem.find('a') else '暂无'
                
                # 房源信息（户型、面积、朝向等）
                house_info = house.find('div', {'class': 'houseInfo'})
                house_info = house_info.text.strip() if house_info else '暂无'
                
                # 位置信息
                position_info = house.find('div', {'class': 'positionInfo'})
                position_info = position_info.text.strip() if position_info else '暂无'
                
                # 总价
                total_price = house.find('div', {'class': 'totalPrice'})
                total_price = total_price.text.strip() if total_price else '暂无'
                
                # 单价
                unit_price = house.find('div', {'class': 'unitPrice'})
                unit_price = unit_price.get('data-price', '暂无') if unit_price else '暂无'
                
                # 关注人数/带看次数
                follow_info = house.find('div', {'class': 'followInfo'})
                follow_info = follow_info.text.strip() if follow_info else '暂无'
                
                # 保存数据
                house_data = {
                    '标题': title,
                    '详情': house_info,
                    '位置': position_info,
                    '总价': total_price,
                    '单价(元/平米)': unit_price,
                    '关注信息': follow_info
                }
                
                self.houses.append(house_data)
                print(f"已采集：{title[:20]}...")
                
            except Exception as e:
                print(f"解析房源数据出错：{e}")
                continue
    
    def crawl(self, max_pages=5):
        """爬取多页数据"""
        print("="*50)
        print("开始爬取链家南山区的房价数据...")
        print("="*50)
        
        for page in range(1, max_pages + 1):
            print(f"\n📄 正在爬取第{page}页...")
            
            # 获取页面
            html = self.get_page_data(page)
            
            # 解析页面
            self.parse_page(html, page)
            
            # 判断是否还有下一页
            if html and '没有找到符合条件的房源' in html:
                print("已到达最后一页，停止爬取")
                break
        
        print("\n" + "="*50)
        print(f"✅ 爬取完成！共采集到{len(self.houses)}条房源信息")
        print("="*50)
    
    def save_to_csv(self, filename='lianjia_nanshan_houses.csv'):
        """保存数据到CSV文件"""
        if self.houses:
            df = pd.DataFrame(self.houses)
            df.to_csv(filename, index=False, encoding='utf-8-sig')
            print(f"📁 数据已保存到 {filename}")
            print(f"📊 文件位置：{os.path.abspath(filename)}")
            
            # 显示统计信息
            print("\n📈 数据统计：")
            print(f"总房源数：{len(df)}")
            
            # 尝试计算平均总价
            try:
                # 提取数字（去掉'万'字）
                df['总价数字'] = df['总价'].str.replace('万', '').astype(float)
                avg_price = df['总价数字'].mean()
                print(f"平均总价：{avg_price:.2f}万")
                
                # 计算单价平均值
                df['单价数字'] = pd.to_numeric(df['单价(元/平米)'], errors='coerce')
                avg_unit_price = df['单价数字'].mean()
                print(f"平均单价：{avg_unit_price:.2f}元/平米")
            except Exception as e:
                print(f"统计数据计算失败：{e}")
        else:
            print("没有数据可保存")

import os

def main():
    print("🏠 链家南山房价爬虫程序")
    print("-" * 30)
    
    # 让用户输入要爬取的页数
    try:
        pages = input("请输入要爬取的页数（建议1-5页，直接回车默认5页）：")
        if pages.strip() == "":
            pages = 5
        else:
            pages = int(pages)
            if pages > 20:
                print("⚠️ 页数太多可能被封IP，建议不超过20页")
                confirm = input("是否继续？(y/n)：")
                if confirm.lower() != 'y':
                    return
    except:
        pages = 5
        print("输入无效，使用默认值5页")
    
    spider = LianjiaSpider()
    
    # 爬取数据
    spider.crawl(max_pages=pages)
    
    # 保存数据
    spider.save_to_csv()
    
    input("\n按回车键退出...")

if __name__ == "__main__":
    main()