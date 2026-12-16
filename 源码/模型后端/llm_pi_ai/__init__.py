'向 llm 注册 pi-ai 通用适配器；每实例一份提供方路由表'
from .. import llm
from ..llm import 缺少凭证
from ...工具.启动环境 import 取启动环境
from ...配置.配置 import json深度相等,安装设置段,设置命名空间
from .适配器 import 派爱适配器
from .异常 import 配置错误
from .目录 import 目录提供方标识列表,目录提供方接受密钥
from .配置 import 配置模式,断言可服务,解析配置表
from .发现 import 发现模型
from .提供方 import 受支持协议
from .认证 import 建认证注入,记录键于
from .登录 import 登记派爱登录流
from . import (
    上下文,
    回放,
    模型,
    流,
    提供方数据,
    提供方数据_生成,
)

__all__=(#仅中文公开名；无英文别名
    '设置空间','配置模式','派爱适配器','受支持协议',
    '路由键','登记事实','目录条目','llm_pi_ai插件','记录键于',
)

设置空间=设置命名空间('llm-pi-ai')

def 路由键(路由项):
    '取出可比较事实上的路由键'
    return 路由项['provider']

def 登记事实(配置表):
    '注册表按路由捕获这些；这里的变更必须重新注册'
    条目=[]
    for 提供方,配置项 in 配置表.items():
        条目.append({
            'provider':提供方,
            'displayName':配置项['displayName'],
            'retryPolicy':配置项['retryPolicy'],
        })
    条目.sort(key=路由键)
    return 条目

def 目录条目(配置表):
    '可配置提供方目录：能认证的已安装目录路由，加上当前配置声明的每条路由'
    目录路由=list(目录提供方标识列表())
    目录集合=set(目录路由)
    条目表={}
    def 声明(提供方,展示名,错误=None):
        条目={'provider':提供方,'displayName':展示名,'settingsNs':设置空间,'settingsPath':['providers',提供方],'declared':提供方 not in 目录集合}
        if 错误 is not None:
            条目['error']=错误
        条目表[提供方]=条目
    #只有声明了密钥方法的目录路由才广告。仅 OAuth 的不出现
    for 提供方 in 目录路由:
        if 目录提供方接受密钥(提供方):
            声明(提供方,提供方)
    for 提供方,配置项 in 配置表.items():
        声明(提供方,配置项['displayName'],配置项['catalogError'] if 'catalogError' in 配置项 else None)
    return list(条目表.values())

class llm_pi_ai插件:
    '为所有已配置提供方路由注册一个通用 pi-ai 适配器'
    依赖=['llm']

    def __init__(自身,上下文,配置值):
        '构造时只暂存，注册留到初始化'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #入口配置按原始对象身份记住解析结果
        上下文=自身.上下文
        配置=自身.配置值
        def 读入口():
            return 配置
        当前=读入口
        上次原始=None
        记住的配置=None
        def 配置表():
            '同一份原始快照复用已解析结果'
            nonlocal 上次原始,记住的配置
            原始=当前()
            if 原始 is 上次原始 and 记住的配置 is not None:
                return 记住的配置
            提供方表=原始['providers'] if 'providers' in 原始 else None
            下一份=解析配置表(提供方表,'deferred')
            上次原始=原始
            记住的配置=下一份
            return 下一份
        配置表()
        def 解析密钥(提供方,配置项):
            '没写 apiKeyEnv 就交还 pi-ai。空串当缺失，有凭证服务就不再读启动环境'
            引用=配置项['apiKeyEnv'] if 'apiKeyEnv' in 配置项 else None
            if 引用 is None:
                return None
            凭证=上下文.获取服务('credentials')
            if 凭证 is not None:
                命中=凭证.解析(引用)
                if 命中 is None:
                    密钥值=None
                else:
                    密钥值=命中['value']
            else:
                环境项=取启动环境(上下文).取(引用)
                if 环境项 is None:
                    密钥值=None
                else:
                    密钥值=环境项['value']
            if 密钥值 is not None and len(密钥值)>0:
                return llm.断言可用接口密钥(密钥值,'llm-pi-ai',引用)
            raise 缺少凭证(
                f'llm-pi-ai: 提供方路由 "{提供方}" 没有凭证；配置解析的是 {引用}，尚未写入。'
                f'请通过 credentials 服务存入 {引用}（网页模型页会写入），或在启动环境中导出。'
                f'只有这条路由应交给 pi-ai 自己发现环境时，才去掉 apiKeyEnv',
            )
        def 解析附件():
            return 上下文.获取服务('attachments')
        def 解析图片访问(附件,引用):
            '把附件宿主路径桥进已挂载的工具执行世界'
            def 映射宿主路径(宿主路径):
                '宿主对象位置到进程路径'
                文件系统=上下文.获取服务('fs')
                if 文件系统 is None:
                    return None
                return 文件系统.宿主路径转进程路径(宿主路径)
            return llm.解析图片附件访问(附件,映射宿主路径,引用)
        降级过的键=set()
        def 回放降级(细节):
            '同一路由与原因只警告一次，不暴露耐久内容'
            警告键=f"{细节.提供方}/{细节.模型}\0{细节.原因}"
            if 警告键 in 降级过的键:
                return
            降级过的键.add(警告键)
            上下文.日志.警告(
                f"llm-pi-ai: 助手历史的回放不可用，路由 {细节.提供方}/{细节.模型}"
                f" 改为发送提供方中立内容（{细节.原因}）",
            )
        #认证面跨配置快照稳定。授权缝出现后再登记登录
        认证面=建认证注入(上下文)
        适配器=派爱适配器({
            'profiles':配置表,
            'resolveApiKey':解析密钥,
            'resolveAttachments':解析附件,
            'resolveImageAccess':解析图片访问,
            'onReplayDegrade':回放降级,
            'auth':认证面,
        })
        def 挂授权(授权上下文):
            登记派爱登录流(授权上下文,认证面)
        上下文.依赖启动(['authorization'],挂授权)#有 authorization 才登记登录
        #目录变了就地替换，避免先拆后挂的空窗
        目录句柄=None
        目录事实=None
        def 确保目录():
            '目录内容没变就不换句柄'
            nonlocal 目录句柄,目录事实
            条目=目录条目(配置表())
            if json深度相等(条目,目录事实):
                return
            if 目录句柄 is None:
                目录句柄=上下文.llm.注册可配置提供方(条目)
            else:
                目录句柄.替换(条目)
            目录事实=条目
        确保目录()
        def 已存密钥(提供方):
            '没点名路由，或当前配置没有这条路由，就没有已存密钥'
            if 提供方 is None:
                return None
            当前配置=配置表()
            if 提供方 not in 当前配置:
                return None
            return 解析密钥(提供方,当前配置[提供方])
        def 发现回调(请求):
            '发现请求没写密钥时，回落到这条路由已经解析到的凭证'
            提供方=请求['provider'] if 'provider' in 请求 else None
            def 取已存():
                return 已存密钥(提供方)
            return 发现模型(请求,取已存)
        上下文.llm.注册模型发现(设置空间,发现回调)
        #路由或政策变了就地替换。空路由集不注册空适配器
        登记=None
        已登记事实=None
        def 确保登记事实():
            '路由集与政策都没变就不换句柄'
            nonlocal 登记,已登记事实
            事实=登记事实(配置表())
            if json深度相等(事实,已登记事实):
                return
            路由=list(配置表().keys())
            if 登记 is None:
                if len(路由)==0:
                    已登记事实=事实
                    return
                登记=上下文.llm.注册适配器(路由,适配器)
            else:
                登记.替换(路由)
            已登记事实=事实
        确保登记事实()
        def 设源(配置源):
            nonlocal 当前
            当前=配置源
        def 变更时():
            '校验失败时保住已注册路由和目录，不留下半截替换'
            try:
                确保登记事实()
            except 配置错误 as 错误:
                上下文.日志.错误('llm-pi-ai: 这次更新被拒绝，已注册路由保持原样')
                上下文.日志.错误(错误)
            try:
                确保目录()
            except 配置错误 as 错误:
                上下文.日志.错误('llm-pi-ai: 这次更新被拒绝，可配置提供方目录保持原样')
                上下文.日志.错误(错误)
        正在装段=True
        def 校验设置(配置值):
            '装段期间延迟校验；装完后只拒绝无法服务的变更'
            提供方表=配置值['providers'] if 'providers' in 配置值 else None
            if 正在装段:
                return 解析配置表(提供方表,'deferred')
            return 断言可服务(配置值,当前())
        安装设置段(上下文,设置空间,配置模式,配置,{
            'validate':校验设置,
            'setSource':设源,
            'onChange':变更时,
        })
        正在装段=False

default=llm_pi_ai插件
