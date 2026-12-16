'会话日志导出的宿主半边：命令、下载路由与下载状态。界面在 客户端插件'
import urllib.parse
from ...依赖.schemastery import 字典字段,整数字段
from ...交互.命令 import 命令定义标识
from ...宿主.web服务器 import 桥接响应
from . import (
    归档,
    路由列表,
    控制器,
)

默认会话日志压缩级别=归档.默认会话日志压缩级别
冲刷活会话日志=归档.冲刷活会话日志
读会话日志文本=归档.读会话日志文本
序列化会话日志=归档.序列化会话日志
会话日志文件名=归档.会话日志文件名
会话日志导出依赖=归档.会话日志导出依赖
会话日志zip条目=归档.会话日志zip条目
会话日志zip文件名=归档.会话日志zip文件名
流式会话日志zip=归档.流式会话日志zip
会话日志导出路径=路由列表.会话日志导出路径
配置模式=字典字段(字典结构={'compressionLevel':整数字段(最小=0,最大=9,默认值=默认会话日志压缩级别)})
配置=配置模式

__all__=[#包根导出同目录模块，以及 index 再导出的值。不转发客户端里的类
    '配置','会话日志导出插件','归档','路由列表',
    '会话日志导出路径','默认会话日志压缩级别','冲刷活会话日志','读会话日志文本',
    '序列化会话日志','会话日志文件名','会话日志导出依赖','会话日志zip条目',
    '会话日志zip文件名','流式会话日志zip',
]


class 会话日志导出插件:
    '登记仅 Web 的 /export 命令，以及 GET、HEAD 下载路由'
    依赖=['commands','webServer']
    Config=配置模式

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        压缩=配置值['compressionLevel'] if 'compressionLevel' in 配置值 else 默认会话日志压缩级别

        def 处理导出(调用):
            '没有尾部参数才请求下载。带路径则拒绝'
            原始=调用['rawInput'].strip()
            if 原始=='':
                return {'kind':'success','text':'已请求下载 Session 日志。'}
            return {'kind':'error','text':'Web 的 /export 命令不接受路径。'}

        def 登记命令():
            '登记 export，拆除时卸掉'
            return 上下文.commands.登记({
                'definitionId':命令定义标识('@deepseek-ai/dsh-session-log-export'),
                'name':'export',
                'description':'把这份 Session 日志下载为 ZIP 归档',
                'handler':处理导出,
            })

        上下文.副作用(登记命令,'session-log-download: command')

        def 处理请求(请求):
            '校验查询，读出根日志，GET 交 ZIP，HEAD 只回状态和头'
            查询={}
            for 键名,查询值 in urllib.parse.parse_qsl(urllib.parse.urlsplit(请求.url).query,keep_blank_values=True):
                查询[键名]=查询值#同名参数留最后一次
            会话标识值=查询['sessionId'] if 'sessionId' in 查询 else None
            后代值=查询['includeDescendants'] if 'includeDescendants' in 查询 else None
            if 会话标识值 is None or len(会话标识值)==0 or (后代值 is not None and 后代值!='true' and 后代值!='false'):
                return 桥接响应('缺少或非法的 sessionId 查询参数',400)
            依赖=会话日志导出依赖(上下文)
            if not 依赖.可用():
                return 桥接响应('会话日志导出不可用：缺少 session-query、session-persistence 或 attachments 服务',500)
            信号=请求.signal#连接断开即中止
            try:#失败时不把宿主路径回给浏览器
                冲刷活会话日志(依赖,会话标识值,信号)
                根内容=读会话日志文本(依赖.会话持久化,会话标识值,信号)
            except Exception:
                return 桥接响应('会话日志导出未能读出已存储的日志',500)#固定句，不回显错误
            if 根内容 is None:
                return 桥接响应('未找到会话',404)
            响应头={
                'content-type':'application/zip',
                'content-disposition':'attachment; filename="'+会话日志zip文件名(会话标识值)+'"',
            }
            if 请求.method!='GET':#HEAD 不带正文
                return 桥接响应(None,200,响应头)
            响应=桥接响应(None,200,响应头)
            响应.body=流式会话日志zip(依赖,根内容,会话标识值,后代值=='true',压缩,信号)#迭代时才压缩
            return 响应

        上下文.webServer.登记获取({
            'path':会话日志导出路径,
            'methods':['GET','HEAD'],
            'requestBody':'buffered',
            'fetch':处理请求,
        })
        下载=控制器.会话日志下载控制器(上下文)
        上下文.提供服务('sessionLogDownload',下载)
        def 登记寿命():
            '拆插件时中止还在飞的请求'
            def 拆除():
                下载.dispose()
            return 拆除
        上下文.副作用(登记寿命,'session-log-download: download lifecycle')
        def 反馈到达(范围):
            '反馈插件到达时菜单多一项，卸掉后收回'
            def 效应():
                下载.设反馈可用(True)
                def 卸():
                    下载.设反馈可用(False)
                return 卸
            范围.副作用(效应,'session-log-download: feedback availability')
        上下文.依赖启动(['feedbackUi'],反馈到达)
        def 命令已执行(会话标识,命令名,结果):
            'export 成功后服务端确认日志可读。这条监听跑在服务端线程，没有页面可点，不发起浏览器下载'
            if 命令名=='export' and 结果['kind']=='success':
                下载.download(会话标识,None)
        上下文.监听('command/executed',命令已执行)

default=会话日志导出插件
