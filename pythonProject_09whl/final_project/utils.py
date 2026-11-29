import datetime
import requests
import urllib.parse
from bs4 import BeautifulSoup
from final_project.config import AMAP_API_KEY

# 自动获取用户所在城市（高德 IP 定位）
def get_user_city() -> str:
    """【升级点 6：自动定位】通过高德官方 API 获取用户的真实所在城市"""
    if not AMAP_API_KEY:
        return "北京"
    try:
        # 高德 IP 定位接口
        url = f"https://restapi.amap.com/v3/ip?key={AMAP_API_KEY}"
        resp = requests.get(url, timeout=3)
        data = resp.json()
        
        if data.get("status") == "1":
            city = data.get("city", "北京")
            # 高德有时候在省市边界或海外访问时，会返回空列表 [] 或空字符串
            if not city or isinstance(city, list) or not isinstance(city, str):
                return "北京"
            return city.replace("市", "")
        return "北京"
    except Exception as e:
        print(f"⚠️ 高德 IP 定位接口请求异常：{e}，默认使用北京。")
        return "北京" # 失败时默认北京

# ----------------- 工具函数 -----------------

def tool_get_current_time() -> str:
    """工具：获取当前时间字符串"""
    now = datetime.datetime.now()
    weekdays = ["一", "二", "三", "四", "五", "六", "日"]
    return f"今天是 {now.strftime('%Y年%m月%d日')}，星期{weekdays[now.weekday()]}。"

def tool_get_weather(query_text: str = "", city: str = "") -> str:
    """工具：查询天气，优先从用户输入提取城市，否则使用 IP 定位城市"""
    if not city:
        city = get_user_city()
    # 如果用户问话里带了城市，优先用
    common_cities = ["北京", "上海", "广州", "深圳", "杭州", "成都", "重庆", "武汉", "西安", "南京", "天津", "苏州", "郑州", "长沙", "沈阳", "青岛", "宁波", "东莞", "昆明", "合肥"]
    for c in common_cities:
        if c in query_text:
            city = c
            break
            
    try:
        url = f"https://wttr.in/{city}?format=j1"
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        current = data["current_condition"][0]
        temp = current["temp_C"]
        feels_like = current["FeelsLikeC"]
        desc = current["lang_zh"][0]["value"] if "lang_zh" in current else current["weatherDesc"][0]["value"]
        return f"【{city}实时天气】：温度 {temp}℃（体感 {feels_like}℃），{desc}。"
    except Exception as e:
        return f"获取天气失败：{str(e)}"

def tool_get_traffic_restriction(query_text: str = "", city: str = "") -> str:
    """【升级：静默降级】工具：查询限行，先调高德 API，失败则降级为 Bing 搜索"""
    if not city:
        city = get_user_city()
    for c in ["北京", "上海", "广州", "深圳", "杭州", "成都"]:
        if c in query_text:
            city = c
            break

    now = datetime.datetime.now()
    weekdays = ["一", "二", "三", "四", "五", "六", "日"]
    date_str = f"今天 {now.strftime('%Y年%m月%d日')}，星期{weekdays[now.weekday()]}。"

    # 方案一：尝试调用高德官方接口
    if AMAP_API_KEY:
        try:
            city_codes = {"北京": "110000", "上海": "310000", "广州": "440100", "深圳": "440300", "杭州": "330100", "成都": "510100"}
            adcode = city_codes.get(city, "110000")
            url = f"https://restapi.amap.com/v3/traffic/status/restriction?key={AMAP_API_KEY}&city={adcode}"
            data = requests.get(url, timeout=5).json()
            
            # 如果高德成功返回
            if data.get("status") == "1":
                restriction = data.get("evaluation", {}).get("restriction")
                if restriction:
                    clean_text = BeautifulSoup(restriction, "html.parser").get_text(separator="\n")
                    return f"【{date_str}】\n【{city}限行规则】：\n{clean_text}"
                return f"【{date_str}】\n【{city}】：今日没有限行规则。"
            else:
                # 终端打印日志，方便你在后台查原因，但用户界面上看不见
                print(f"⚠️ 高德限行API返回异常：{data.get('info')}，准备降级 Bing 搜索...")
        except Exception as e:
            print(f"⚠️ 高德限行API请求异常：{e}，准备降级 Bing 搜索...")

    # 方案二：高德失败或未配置，静默降级使用 Bing 搜索
    try:
        print(f"🔍 正在使用 Bing 搜索 {city} 的限行信息...")
        search_query = f"{city} 今天 限行尾号"
        search_result = web_search(search_query)
        # 检查 Bing 搜索是否有结果
        if search_result and "未找到" not in search_result and "搜索失败" not in search_result:
            return f"【{date_str}】\n（注：高德API未返回数据，以下为全网搜索结果，请参考）\n{search_result}"
    except Exception as e:
        pass

    # 方案三：都失败了，给模型一个兜底提示
    return f"【{date_str}】\n获取限行数据失败，请提示用户去交管局官网查询。"

def tool_get_distance(origin: str, destination: str) -> str:
    """工具：计算出发地到目的地的直线距离"""
    if not AMAP_API_KEY:
        return "未配置高德 Key。"
    if not origin:
        origin = get_user_city()
    try:
        url_user = f"https://restapi.amap.com/v3/geocode/geo?key={AMAP_API_KEY}&address={origin}"
        resp_user = requests.get(url_user, timeout=5).json()
        if resp_user.get("status") != "1" or not resp_user.get("geocodes"):
            return f"无法获取出发地【{origin}】的经纬度。"
        user_location = resp_user["geocodes"][0]["location"]
        
        url_dest = f"https://restapi.amap.com/v3/geocode/geo?key={AMAP_API_KEY}&address={destination}"
        resp_dest = requests.get(url_dest, timeout=5).json()
        if resp_dest.get("status") != "1" or not resp_dest.get("geocodes"):
            return f"无法获取目的地【{destination}】的经纬度。"
        dest_location = resp_dest["geocodes"][0]["location"]
        
        url_distance = f"https://restapi.amap.com/v3/distance?key={AMAP_API_KEY}&origins={user_location}&destination={dest_location}&type=0"
        resp_dist = requests.get(url_distance, timeout=5).json()
        
        if resp_dist.get("status") == "1" and resp_dist.get("results"):
            distance_km = int(resp_dist["results"][0]["distance"]) / 1000
            return f"【位置查询】\n起点：{origin}，终点：{destination}\n两地直线距离约为：{distance_km:.1f} 公里。\n"
        return "距离计算失败。"
    except Exception as e:
        return f"距离计算失败：{str(e)}"

def web_search(query: str) -> str:
    """【升级点 7：智能联网】工具：使用 Bing 搜索获取最新新闻和摘要"""
    try:
        url = f"https://cn.bing.com/search?q={urllib.parse.quote(query)}"
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=5)
        soup = BeautifulSoup(resp.text, 'html.parser')
        results = soup.find_all("li", class_="b_algo")
        if not results:
            return "未找到相关搜索结果。"
        formatted_results = []
        for idx, res in enumerate(results[:3], 1):
            title_tag = res.find("h2")
            title = title_tag.text.strip() if title_tag else "无标题"
            snippet_tag = res.find("p")
            snippet = snippet_tag.text.strip() if snippet_tag else "无摘要"
            formatted_results.append(f"【结果{idx}】\n标题：{title}\n摘要：{snippet}")
        return "\n\n".join(formatted_results)
    except Exception as e:
        return f"搜索失败：{str(e)}"