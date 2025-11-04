# uvicorn search_paper:app --reload --host 0.0.0.0 --port 8000
import os

from playwright.sync_api import Playwright, sync_playwright
from playwright.async_api import async_playwright
from lxml.etree import HTML
from fastapi import FastAPI, Request, APIRouter, UploadFile, File
# 导入 定时器
# from time import sleep
from markitdown import MarkItDown


# 如果是《方式三》安装的，需要指定路径
# chromium_path = "xxxxx/chromium-<version>/chrome-mac/Chromium.app/Contents/MacOS/Chromium"
router = APIRouter(prefix="/api/v1/llm-base", tags=["root"])
app = FastAPI()


def extract_content(html_tree, num, data=None):
    for i in range(1, num + 1):
        title = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/div/a[1]//text()')
        data_id = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/div/a[1]/@data-id')
        source = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[1]/a//text()')
        authors = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[2]/font//text()')
        magic_str = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[3]/strong/text()')[0]
        if isinstance(magic_str, str) and magic_str.startswith("摘") and magic_str.endswith("要"):
            print(magic_str)
            abstract = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[3]/text()')
            keywords = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[4]/font/text()')
        else:
            abstract = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[4]/text()')
            keywords = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[5]/font/text()')
        print(keywords)
        data.append({"title": "".join(title), "id":data_id, "source": "".join(source), "authors": " ".join(authors), "abstract": "".join(abstract), "keywords": " ".join(keywords)})
    return data


# 创建浏览器
def run(playwright: Playwright, keyword="PBL") -> None:
    # 创建浏览器
    browser = playwright.chromium.launch(headless=True)
    # 如果通过《方式三》创建的，需要指定一下路径，要不然会找不到
    # browser = playwright.chromium.launch(executable_path=chromium_path, headless=False)

    # 使用 selenium 如果要打开多个网页，需要创建多个浏览器，但是 playwright 中只需要创建多个上下文即可
    # 例如：content1 = browser.new_context()、content2 = browser.new_context() 分别去访问网页做处理
    content = browser.new_context()

    # 每个 content 就是一个会话窗口，可以创建自己的页面，也就是浏览器上的 tab 栏，在每个会话窗口中，可以创建多个页面，也就是多个 tab 栏
    # 例如：page1 = content.new_page()、page2 = content.new_page() 封面去访问页面
    page = content.new_page()

    # 页面打开指定网址
    page.goto("https://www.ncpssd.cn")

    # 找到百度输入框（ locator 会自动识别传入的选择器是 css xpath .... 不需要像 selenium 指定 By.XPATH/ID 这样的 ）
    # page.locator('//input[@id="kw"]').fill('周杰伦') # 也可以写成下面这样：
    page.fill('//input[@id="text_search"]', keyword)

    # 点击百度一下进行搜索
    # page.locator('//input[@id="su"]').click() # 也可以写成下面这样：
    page.click('//button[@id="but_search"]')
    with page.expect_popup() as new_page_info:
        # new_page_info.wait_for_timeout(3000)
        new_page = new_page_info.value
        new_page.wait_for_load_state("load")
        html_str = new_page.content()
    #   print(page.content())

    with open("./data.txt", "w", encoding="utf-8") as f:
        f.write(html_str)
    html_tree = HTML(html_str)
    num = len(html_tree.xpath('//ul[@id="ul_articlelist"]/li'))
    print(num)
    data = []
    for i in range(1, num + 1):
        title = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/div/a[1]//text()')
        source = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[1]/a//text()')
        authors = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[2]/font//text()')
        magic_str = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[3]/strong/text()')[0]
        if isinstance(magic_str, str) and magic_str.startswith("摘") and magic_str.endswith("要"):
            print(magic_str)
            abstract = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[3]/text()')
            keywords = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[4]/font/text()')
        else:
            abstract = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[4]/text()')
            keywords = html_tree.xpath(f'//ul[@id="ul_articlelist"]/li[{i}]/p[5]/font/text()')
        print(keywords)
        # download_num = html_tree.xpath(
        #     f'//ul[@id="ul_articlelist"]/li[{i}]/p[5]/strong//text()'
        # )
        data.append({"title": "".join(title), "source": "".join(source), "authors": " ".join(authors), "abstract": "".join(abstract), "keywords": " ".join(keywords)})
    # 延迟关闭（为啥需要延迟一下，这里是用于测试，因为代码执行完马上就回关闭，运行太快了，还以为崩溃了
    # 暂时没找到配置不需要进行自动关闭，但是肯定跟 selenium 一样有这个配置）
    # sleep(10) # 之前使用使用 sleep 的方式进行等待，传入的是单位是秒
    # 但是在 playwright 中有自带的延迟等待，单位是毫秒
    # page.wait_for_timeout(1000000000)
    # 使用完成关闭上下文（也就是会话窗口）
    content.close()
    # 关闭浏览器
    browser.close()
    return data


def run_advance(playwright: Playwright, kws="PBL、素质教育") -> None:
    kw_list = kws.split("、")
    length = len(kw_list)
    if length < 1 or length > 5 or not kws:
        return {"code": 1, "msg": "搜索关键词不能为空或者超过5个"}
    if length == 5:
        length -= 1
    # 创建浏览器
    browser = playwright.chromium.launch(headless=True)
    # 如果通过《方式三》创建的，需要指定一下路径，要不然会找不到
    # browser = playwright.chromium.launch(executable_path=chromium_path, headless=False)

    # 使用 selenium 如果要打开多个网页，需要创建多个浏览器，但是 playwright 中只需要创建多个上下文即可
    # 例如：content1 = browser.new_context()、content2 = browser.new_context() 分别去访问网页做处理
    content = browser.new_context()

    # 每个 content 就是一个会话窗口，可以创建自己的页面，也就是浏览器上的 tab 栏，在每个会话窗口中，可以创建多个页面，也就是多个 tab 栏
    # 例如：page1 = content.new_page()、page2 = content.new_page() 封面去访问页面
    page = content.new_page()

    # 页面打开指定网址
    # page.goto("https://www.ncpssd.cn", wait_until="domcontentloaded", timeout=60000)
    page.goto("https://www.ncpssd.cn", timeout=60000)

    # 找到百度输入框（ locator 会自动识别传入的选择器是 css xpath .... 不需要像 selenium 指定 By.XPATH/ID 这样的 ）
    # page.locator('//input[@id="kw"]').fill('周杰伦') # 也可以写成下面这样：
    if len(kw_list) <= 1:
        page.fill('//input[@id="text_search"]', kw_list[0])
        # 点击百度一下进行搜索
        # page.locator('//input[@id="su"]').click() # 也可以写成下面这样：
        page.click('//button[@id="but_search"]')
        with page.expect_popup() as new_page_info:
            # new_page_info.wait_for_timeout(3000)
            new_page = new_page_info.value
            new_page.wait_for_load_state("load")
            html_str = new_page.content()
        #   print(page.content())
    else:
        page.click('//div[@class="se_three"]')
        for i in range(0, length - 1):
            page.click('//img[@src="/images/add1.png"]')

        for i in range(0, length):
            # 选择模糊搜索
            page.click(f"//div[@id='ul_text']/ul[{i+1}]/li[1]")
            page.click(f"//div[@id='ul_text']/ul[{i+1}]/li[1]//dl/dd[2]")
            # 填写关键词
            page.fill(f"//div[@id='ul_text']/ul[{i+1}]/li[2]//input", kw_list[i])
            # 每个条件的过滤选项选择：题名/关键词 选项
            if i >= 1:
                page.click(f"//div[@id='ul_text']/ul[{i+1}]/li[3]/div/div[2]")
                page.click(f"//div[@id='ul_text']/ul[{i+1}]/li[3]/div/div[2]//dl/dd[1]")
            # 每个条件选项之间的逻辑关系选择：OR
                page.click(f"//div[@id='ul_text']/ul[{i+1}]/li[3]/div/div[1]")
                page.click(f"//div[@id='ul_text']/ul[{i+1}]/li[3]/div/div[1]//dl/dd[2]")

            # page.fill(f"//div[@id='ul_text']/ul[{i+1}]")
            # page.wait_for_timeout(100000000)
        page.click(f"//div[@id='ul_text']/ul[{i+2}]/li[1]")
        page.click("//div[@class='trace-s']/a[1]")
        with page.expect_popup() as new_page_info:
            # new_page_info.wait_for_timeout(3000)
            new_page = new_page_info.value
            new_page.wait_for_load_state("load")
            # new_page.wait_for_timeout(100000000)
            new_page.click("//a[@id='order_default']")
            html_str = new_page.content()
    # page.wait_for_timeout(100000000)
    with open("./data.txt", "w", encoding="utf-8") as f:
        f.write(html_str)
    html_tree = HTML(html_str)
    num = len(html_tree.xpath('//ul[@id="ul_articlelist"]/li'))
    print(num)
    data = extract_content(html_tree, num, data=[])
    next_page_ele = new_page.locator("//div[@id='layui-laypage-0']/a[1]")
    if next_page_ele.count() > 0:
        next_page_ele.click()
        html_str1 = new_page.content()
        html_tree1 = HTML(html_str1)
        num1 = len(html_tree1.xpath('//ul[@id="ul_articlelist"]/li'))
        data = extract_content(html_tree1, num1, data=data)
    print(data)
    print(len(data))
    # 延迟关闭（为啥需要延迟一下，这里是用于测试，因为代码执行完马上就回关闭，运行太快了，还以为崩溃了
    # 暂时没找到配置不需要进行自动关闭，但是肯定跟 selenium 一样有这个配置）
    # sleep(10) # 之前使用使用 sleep 的方式进行等待，传入的是单位是秒
    # 但是在 playwright 中有自带的延迟等待，单位是毫秒
    # page.wait_for_timeout(100000000)
    # 使用完成关闭上下文（也就是会话窗口）
    content.close()
    # 关闭浏览器
    browser.close()
    return data


@router.post("/search/paper")
def reload(q: str = "PBL", num: int = 10):
    # 调用
    with sync_playwright() as playwright:
        data = run_advance(playwright, kws=q)
    print(data)
    if len(data) > 10:
        return data[:num]
    return data


@router.post("/markitdown")
async def markitdown(file: UploadFile = File()):
    fname = file.filename
    save_path = os.path.join('./resources/', fname)
    if not os.path.exists(save_path):
        with open(save_path, 'wb') as f:
            data = await file.read()
            f.write(data)
    md = MarkItDown(enable_plugins=False)
    result = md.convert(save_path)
    return result.text_content

app.include_router(router)
