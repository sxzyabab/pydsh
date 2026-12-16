'描述符仓、变更广播与四个注册视图的数据形态'
from .注册表键 import (
    拼端点,拒绝,校验非空,校验段,校验线路名,校验编解码,挂寿命,引用相同才删,
)

__all__=[
    '变更源','描述符仓','本地注册视图','远程注册视图','查找注册视图',
    '上下文注册视图','资源注册视图','校验一条调用',
]

class 变更源:
    '向当前监听器广播变更。单个监听器失败不影响其余监听器'
    def __init__(自身,报告):
        '记下观察者失败报告函数'
        自身.报告=报告
        自身.监听器集合=set()

    def 订阅(自身,上下文,监听器):
        '用副作用绑定订阅寿命'
        监听器集合=自身.监听器集合

        def 装上():
            监听器集合.add(监听器)

        def 拆掉():
            监听器集合.discard(监听器)

        return 挂寿命(上下文,'typert registry subscription',装上,拆掉)

    def 发出(自身,变更):
        '隔离单个监听器失败'
        for 监听器 in list(自身.监听器集合):
            try:
                监听器(变更)
            except Exception as 错误:
                自身.报告(变更,错误)

class 描述符仓:
    '按端点与调用 id 存放本地或远程描述符'
    def __init__(自身,种类,报告):
        '创建变更源'
        自身.种类=种类
        自身.条目={}
        自身.标识表={}
        自身.历史=set()
        自身.变更=变更源(报告)

    def 校验(自身,描述符列表):
        '逐条校验调用，再拒绝本批或已登记的端点与 id'
        端点集合=set()
        标识集合=set()
        for 描述符 in 描述符列表:
            校验一条调用(描述符)
            端点=拼端点(描述符)
            if 端点 in 端点集合 or 端点 in 自身.条目:
                拒绝(f'类型化远程调用：{自身.种类} 端点 "{端点}" 已经登记')
            if 描述符['id'] in 标识集合 or 描述符['id'] in 自身.标识表:
                拒绝(f'类型化远程调用：{自身.种类} 调用 "{描述符["id"]}" 已经登记')
            端点集合.add(端点)
            标识集合.add(描述符['id'])

    def 提交(自身,拥有者,描述符列表):
        '先写入再广播'
        for 描述符 in 描述符列表:
            条目={'descriptor':描述符,'owner':拥有者}
            端点=拼端点(描述符)
            自身.条目[端点]=条目
            自身.标识表[描述符['id']]=条目
            自身.历史.add(端点)
        for 描述符 in 描述符列表:
            自身.变更.发出({'kind':自身.种类,'key':拼端点(描述符)})

    def 撤回(自身,拥有者,描述符列表):
        '非本拥有者则跳过'
        移除清单=[]
        for 描述符 in 描述符列表:
            端点=拼端点(描述符)
            条目=自身.条目.get(端点)
            if 条目 is None or 条目['owner'] is not 拥有者:
                continue
            del 自身.条目[端点]
            if 自身.标识表.get(描述符['id']) is 条目:
                del 自身.标识表[描述符['id']]
            移除清单.append(端点)
        for 端点 in 移除清单:
            自身.变更.发出({'kind':自身.种类,'key':端点})

    def 取(自身,端点):
        '缺席为 None'
        条目=自身.条目.get(端点)
        if 条目 is None:
            return None
        return 条目['descriptor']

    def 曾见(自身,端点):
        '即使已撤回也返回 True'
        return 端点 in 自身.历史

    def 列出(自身):
        '按注册顺序抽出描述符'
        return [条目['descriptor'] for 条目 in 自身.条目.values()]

    def 订阅(自身,上下文,监听器):
        '委托给变更源'
        return 自身.变更.订阅(上下文,监听器)

class 本地注册视图:
    '本地调用面。方法名是跨包调用的服务面'
    def __init__(自身,取,曾见,列出,订阅):
        '记下四个调用'
        自身.get=取
        自身.hasSeen=曾见
        自身.list=列出
        自身.subscribe=订阅

class 远程注册视图:
    '远程注册面'
    def __init__(自身,登记,取,列出,订阅):
        '记下四个调用'
        自身.register=登记
        自身.get=取
        自身.list=列出
        自身.subscribe=订阅

class 查找注册视图:
    '查找注册面'
    def __init__(自身,登记,配置,取,声明,键列表,订阅):
        '记下六个调用'
        自身.register=登记
        自身.configure=配置
        自身.get=取
        自身.definitions=声明
        自身.keys=键列表
        自身.subscribe=订阅

class 上下文注册视图:
    'Context 注册面'
    def __init__(自身,登记宿主,配置宿主,登记客户端,取宿主,取客户端,订阅):
        '记下六个调用'
        自身.registerHost=登记宿主
        自身.configureHost=配置宿主
        自身.registerClient=登记客户端
        自身.getHost=取宿主
        自身.getClient=取客户端
        自身.subscribe=订阅

class 资源注册视图:
    '资源种类注册面'
    def __init__(自身,登记,取,条目,订阅):
        '记下四个调用'
        自身.register=登记
        自身.get=取
        自身.entries=条目
        自身.subscribe=订阅

def 校验一条调用(描述符):
    '一条调用描述符的线路、参数、取消、作用域与接收者'
    #标识、服务键、命名空间和方法先过段名；实现名不能含 #
    校验非空('调用标识',描述符['id'])
    校验段('调用服务键',描述符['service'])
    校验线路名('调用命名空间',描述符['namespace'])
    校验线路名('调用方法',描述符['method'])
    if 描述符.get('implementation') is not None:
        实现名=描述符['implementation']
        if not isinstance(实现名,str) or len(实现名)==0 or '#' in 实现名:
            拒绝(f'类型化远程调用：调用实现名 "{实现名}" 必须是非空方法名')
    校验编解码(描述符['result'],描述符['id']+' 的结果')
    #参数线路不能重复；lookup 不能缺席，json 不能带查找键
    线路集合=set()
    for 参数 in 描述符['parameters']:
        校验线路名('参数名',参数['name'])
        校验线路名('参数线路字段',参数['wire'])
        if 参数['wire'] in 线路集合:
            拒绝(f'类型化远程调用：调用 "{描述符["id"]}" 重复了线路字段 "{参数["wire"]}"')
        线路集合.add(参数['wire'])
        if 参数['source']=='lookup':
            if 参数.get('acceptsUndefined') is not None:
                拒绝(f'类型化远程调用：调用 "{描述符["id"]}" 的查找参数 "{参数["name"]}" 不能接受缺席')
            if 参数.get('lookup') is None:
                拒绝(f'类型化远程调用：调用 "{描述符["id"]}" 的查找参数 "{参数["name"]}" 没有查找键')
            校验段('查找键',参数['lookup'])
        elif 参数.get('lookup') is not None:
            拒绝(f'类型化远程调用：调用 "{描述符["id"]}" 的 JSON 参数 "{参数["name"]}" 声明了查找键')
        校验编解码(参数['codec'],描述符['id']+' 的参数 '+参数['name'])
    #取消只认 signal，模式只认 stream，上行单独过编解码
    取消=描述符.get('cancellation')
    if 取消 is not None and 取消.get('parameter')!='signal':
        拒绝(f'类型化远程调用：调用 "{描述符["id"]}" 的取消参数必须是 signal')
    调用模式=描述符.get('mode')
    if 调用模式 is not None and 调用模式!='stream':
        拒绝(f'类型化远程调用：调用 "{描述符["id"]}" 的模式必须是 stream')
    上行=描述符.get('uplink')
    if 上行 is not None:
        校验编解码(上行['codec'],描述符['id']+' 的上行')
    #直接作用域必须对准那唯一的查找参数
    if 描述符.get('scope') is not None:
        if 描述符['invocation']['kind']!='direct':
            拒绝(f'类型化远程调用：调用 "{描述符["id"]}" 的 Context 接收者不能再声明直接作用域投影')
        校验段('作用域 Context 键',描述符['scope']['context'])
        校验线路名('作用域线路字段',描述符['scope']['wire'])
        查找列表=[候选 for 候选 in 描述符['parameters'] if 候选['source']=='lookup']
        查找参数=查找列表[0] if len(查找列表)==1 else None
        线路=描述符['scope']['wire']
        if 查找参数 is None or 查找参数['wire']!=线路 or 查找参数.get('lookup')!=描述符['scope']['context']:
            拒绝(f'类型化远程调用：调用 "{描述符["id"]}" 的作用域线路 "{线路}" 必须选中它唯一的查找参数')
    #Context 接收者的线路不能和参数撞名
    if 描述符['invocation']['kind']=='context':
        校验段('Context 键',描述符['invocation']['context'])
        校验线路名('Context 线路字段',描述符['invocation']['wire'])
        if 描述符['invocation']['wire'] in 线路集合:
            拒绝(f'类型化远程调用：调用 "{描述符["id"]}" 重复了线路字段 "{描述符["invocation"]["wire"]}"')
        校验编解码(描述符['invocation']['codec'],描述符['id']+' 的 Context')
