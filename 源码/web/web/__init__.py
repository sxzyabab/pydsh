'''本包术语：
网络插件：每个上下文一份的 web 访问服务。搜索和抓取各有一张提供方表。
解析提供方：执行时才选定。已配置的 id 优先；没配置时必须恰好有一个可用提供方。
谁注册提供方，谁在纤程拆除时摘掉。
'''
import os
from dataclasses import dataclass as 数据类
from ...依赖.schemastery import 字符串字段
from ...依赖.cordis import 服务
from .异常 import (
    网络错误,网址非法,网址被拒绝,内容类型不支持,响应过大,抓取超时,重定向被拒,
    提供方失败,缺少凭据,配置提供方缺失,配置提供方不可用,没有提供方,提供方歧义,提供方重复,
    取失败码,
)

__all__=[
    '包名','网络','网络错误','取失败码',
    '网址非法','网址被拒绝','内容类型不支持','响应过大','抓取超时','重定向被拒',
    '提供方失败','缺少凭据','配置提供方缺失','配置提供方不可用','没有提供方','提供方歧义','提供方重复',
    '搜索提供方环境键','抓取提供方环境键','网络运行时配置字段',
]

搜索提供方环境键='DSH_WEB_SEARCH_PROVIDER'
抓取提供方环境键='DSH_WEB_FETCH_PROVIDER'
网络运行时配置字段=('searchProvider','fetchProvider')
包名='@deepseek-ai/dsh-web'

@数据类
class 提供方选择:
    '一次解析用的注册表，以及可选的配置 id。没配置时配置标识为空'
    注册表:dict
    配置标识:object=None

def 解析提供方(选择):
    """解析出选定提供方，或抛出对应的网络错误。
    选择从不依赖注册顺序"""
    配置标识=选择.配置标识
    注册表=选择.注册表
    if 配置标识 is not None:
        提供方=注册表[配置标识] if 配置标识 in 注册表 else None
        if 提供方 is None:
            raise 配置提供方缺失(f'配置的网页提供方 {配置标识!r} 没有登记')
        if 提供方.可用() is not True:
            raise 配置提供方不可用(f'配置的网页提供方 {配置标识!r} 已登记但当前不可用')
        return 提供方
    可用列表=[]
    for 提供方 in 注册表.values():
        if 提供方.可用() is True:
            可用列表.append(提供方)
    if len(可用列表)==0:
        raise 没有提供方('没有登记任何可用的网页提供方')
    if len(可用列表)>1:
        标识拼接=', '.join([str(方.id) for 方 in 可用列表])
        raise 提供方歧义(f'登记了多个可用的网页提供方（{标识拼接}）；请显式配置一个')
    return 可用列表[0]

def 截断来源(结果,上限):
    '对搜索结果强制 maxResults：截断 sources[] 并打标记'
    来源列表=list(结果['sources'])
    if 上限 is None or len(来源列表)<=上限:
        return 结果
    下一={'sources':来源列表[:上限],'truncated':True}
    if 'content' in 结果:#有内容则保留，缺席不加键
        下一['content']=结果['content']
    return 下一

class 网络插件(服务):
    '每个上下文一份。执行时按配置 id 或唯一可用提供方选定'
    Config={
        'searchProvider':字符串字段(),
        'fetchProvider':字符串字段(),
    }

    def __init__(自身,上下文,配置=None):
        """以 web 名注册服务。
        环境变量 DSH_WEB_*_PROVIDER 与配置字段等价，不是隐藏优先级链"""
        super().__init__(上下文,'web')
        if 配置 is None:
            配置={}
        搜索标识=配置['searchProvider'] if 'searchProvider' in 配置 else None
        if 搜索标识 is None:
            搜索标识=os.environ[搜索提供方环境键] if 搜索提供方环境键 in os.environ else None
        抓取标识=配置['fetchProvider'] if 'fetchProvider' in 配置 else None
        if 抓取标识 is None:
            抓取标识=os.environ[抓取提供方环境键] if 抓取提供方环境键 in os.environ else None
        自身.搜索提供方标识=搜索标识
        自身.抓取提供方标识=抓取标识
        自身.搜索提供方表={}
        自身.抓取提供方表={}

    def 注册搜索提供方(自身,提供方):
        """注册搜索提供方。
        id 已占用则抛 WEB_DUPLICATE_PROVIDER。
        返回拆除器"""
        return 自身.注册提供方(自身.搜索提供方表,提供方)

    def 注册抓取提供方(自身,提供方):
        """注册抓取提供方。
        id 已占用则抛 WEB_DUPLICATE_PROVIDER。
        返回拆除器"""
        return 自身.注册提供方(自身.抓取提供方表,提供方)

    def 注册提供方(自身,提供方表,提供方):
        """写入一张提供方注册表。
        id 已占用则拒绝；纤程销毁时注销"""
        标识=提供方.id
        if 标识 in 提供方表:
            raise 提供方重复(f'id 为 {标识!r} 的网页提供方已经登记过了')
        def 挂上():
            '写入注册表并在拆除时删除'
            提供方表[标识]=提供方
            def 摘掉():
                '销毁时从注册表删除'
                提供方表.pop(标识,None)
            return 摘掉
        释放=自身.ctx.副作用(挂上,'web.registerProvider()')
        def 同步拆除():
            '丢掉副作用返回值的同步拆除'
            释放()
        return 同步拆除

    def 搜索(自身,请求,信号=None):
        '经选定提供方跑一次搜索；强制 request.maxResults，多返回则截断 sources[] 并置 truncated'
        提供方=解析提供方(提供方选择(自身.搜索提供方表,自身.搜索提供方标识))
        结果=提供方.搜索(请求,信号)
        return 截断来源(结果,请求['maxResults'] if 'maxResults' in 请求 else None)

    def 抓取(自身,请求,信号=None):
        """经选定提供方检索一个 URL。
        非 2xx 响应是结果，不是抛错"""
        提供方=解析提供方(提供方选择(自身.抓取提供方表,自身.抓取提供方标识))
        return 提供方.抓取(请求,信号)

网络=网络插件
default=网络插件
