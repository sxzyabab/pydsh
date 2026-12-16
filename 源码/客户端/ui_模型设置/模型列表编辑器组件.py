'pi-ai 档案上的模型列表，以及向端点询问可用模型'
from .模型设置规格 import (
    行号模式,文本自,目录结果,读模型列表规格,
)
from .DeepSeek模型编辑器 import 格式化容量,解析容量
from .模型表行 import 写输入类型
from .模型列表编辑器渲染 import 模型列表

__all__=['模型列表编辑']


class 模型列表编辑:
    '''pi-ai 目录的挑选、展开与候选。
    不是组件：目录长在持有它的那张卡里，卡一刷新就按这里的状态把整块重画。'''

    def __init__(自身,刷新):
        '本地挑选、展开和键入都留在这一份状态上'
        自身.刷新=刷新#开合与候选变化只换这一块，由持有它的卡重画
        自身.属性=None#这一轮画过的份额。候选对话框不在卡的重画路径上，只能读它
        自身.忙=False
        自身.失败=None
        自身.继承目录=None
        自身.已读键=None
        自身.候选=None
        自身.已选=set()
        自身.查询=''
        自身.已展开=set()
        自身.编辑中={}

    def 新建列表节(自身,属性):
        '记下这一轮的份额，交出目录整棵'
        自身.属性=属性
        return 模型列表(自身,读模型列表规格(属性))
    def 读目录(自身,规格):
        '已安装提供方的目录不走端点。提供方变了才再问'
        提供方=规格.目录提供方
        探询=规格.探询
        if 提供方 == None:
            自身.继承目录=None
            自身.已读键=None
            return
        键=(提供方,探询.设置命名空间)
        if 自身.已读键==键:
            return
        应答=规格.操作.探询模型(
            探询.设置命名空间,{'provider':提供方})
        if 应答['kind']=='found':
            模型=应答['models']
            if type(模型) is not list and type(模型) is not tuple:
                模型=()
            自身.继承目录=目录结果(提供方=提供方,模型=tuple(模型))
            自身.失败=None
        else:
            自身.继承目录=目录结果(提供方=提供方,模型=())
            自身.失败=应答['message']
        自身.已读键=键

    def 目录模型(自身,规格):
        '已探询到的目录模型。提供方对不上时没有'
        目录=自身.继承目录
        if 目录 is None:
            return None
        if 目录.提供方!=规格.目录提供方:
            return None
        return 目录.模型

    def 输入默认表(自身,目录模型):
        '按模型标识读出目录里的输入类型'
        结果={}
        if 目录模型 is None:
            return 结果
        for 项 in 目录模型:
            if type(项) is not dict or 'id' not in 项:
                continue
            输入=None
            if 'inputModalities' in 项:
                值=项['inputModalities']
                if type(值) is list or type(值) is tuple:
                    输入=tuple(值)
            结果[项['id']]=输入
        return 结果

    def 容量文本(自身,序号,模型,字段):
        '键入中的原文，否则把存量拼短'
        键=str(序号)+':'+字段
        if 键 in 自身.编辑中:
            return 自身.编辑中[键]
        值=模型.get(字段)
        if type(值) is int or type(值) is float:
            if type(值) is not bool:
                return 格式化容量(值)
        return ''

    def 计算改容量回调(自身,序号,字段):
        '记下原文并解析写进行'
        def 改容量(文本):
            '收到键入原文'
            自身.编辑中[str(序号)+':'+字段]=文本
            自身.补丁(序号,{字段:解析容量(文本)})
        return 改容量

    def 计算改字段回调(自身,序号):
        '清空的可选字段从档案里拿掉'
        def 改字段(字段名,取值):
            '写入一个字段'
            自身.补丁(序号,{字段名:取值})
        return 改字段

    def 补丁(自身,下标,改动):
        '替换一行里的若干字段，空值从行里拿掉'
        规格=读模型列表规格(自身.属性)
        下一=[]
        序=0
        for 项 in 规格.模型列表:
            if 序!=下标:
                下一.append(项)
            else:
                清掉=set()
                for 键,值 in 改动.items():
                    if 值 is None or 值=='':
                        清掉.add(键)
                合并=dict(项)
                合并.update(改动)
                留下={}
                for 键,值 in 合并.items():
                    if 键 not in 清掉:
                        留下[键]=值
                下一.append(留下)
            序=序+1
        规格.变更(tuple(下一))
        自身.刷新()

    def 计算改输入回调(自身,序号):
        '整行替换，保留这一行以外的模型'
        def 改输入(已选):
            '收到新的输入类型'
            规格=读模型列表规格(自身.属性)
            当前=None
            if 序号<len(规格.模型列表):
                当前=规格.模型列表[序号]
            if type(当前) is not dict:
                return
            自身.换行(序号,写输入类型(当前,'input',已选))
        return 改输入

    def 计算改推理回调(自身,序号):
        '写入或去掉 reasoningEfforts'
        def 改推理(条目):
            '收到新的推理档位'
            规格=读模型列表规格(自身.属性)
            当前=None
            if 序号<len(规格.模型列表):
                当前=规格.模型列表[序号]
            if type(当前) is not dict:
                return
            下一=dict(当前)
            if 条目 is None:
                if 'reasoningEfforts' in 下一:
                    del 下一['reasoningEfforts']
            else:
                下一['reasoningEfforts']=dict(条目)
            自身.换行(序号,下一)
        return 改推理

    def 换行(自身,序号,下一):
        '整行替换'
        结果=[]
        序=0
        for 项 in 读模型列表规格(自身.属性).模型列表:
            if 序==序号:
                结果.append(下一)
            else:
                结果.append(项)
            序=序+1
        读模型列表规格(自身.属性).变更(tuple(结果))
        自身.刷新()

    def 计算切换回调(自身,序号):
        '开着就收，收着就开'
        def 切换():
            '点模型选项'
            if 序号 in 自身.已展开:
                自身.已展开.remove(序号)
            else:
                自身.已展开.add(序号)
            自身.刷新()
        return 切换

    def 计算移除回调(自身,序号):
        '删行，展开与缓冲跟着行号走'
        def 移除():
            '点删除模型'
            规格=读模型列表规格(自身.属性)
            下一=[]
            序=0
            for 项 in 规格.模型列表:
                if 序!=序号:
                    下一.append(项)
                序=序+1
            规格.变更(tuple(下一))
            新展开=set()
            for 在 in 自身.已展开:
                if 在<序号:
                    新展开.add(在)
                elif 在>序号:
                    新展开.add(在-1)
            自身.已展开=新展开
            新缓冲={}
            for 键,文 in 自身.编辑中.items():
                在=int(键[:键.index(':')])
                if 在==序号:
                    continue
                if 在>序号:
                    新键=行号模式.sub(str(在-1),键,count=1)
                else:
                    新键=键
                新缓冲[新键]=文
            自身.编辑中=新缓冲
            自身.刷新()
        return 移除

    def 点击_恢复按钮(自身,事件=None):
        '回到继承，清掉本列表的展开和缓冲'
        自身.已展开=set()
        自身.编辑中={}
        规格=读模型列表规格(自身.属性)
        if 规格.重置 is not None:
            规格.重置()

    def 点击_添加按钮(自身,事件=None):
        '末尾加一行空标识'
        规格=读模型列表规格(自身.属性)
        下一=list(规格.模型列表)
        下一.append({'id':''})
        规格.变更(tuple(下一))

    def 点击_选择按钮(自身,事件=None):
        '按表单上现在的端点、协议和密钥去问'
        规格=读模型列表规格(自身.属性)
        自身.忙=True
        自身.失败=None
        自身.刷新()
        探询=规格.探询
        请求={}
        if 探询.提供方 != None:
            请求['provider']=探询.提供方
        if type(探询.基址) is str and len(探询.基址)>0:
            请求['baseURL']=探询.基址
        if 探询.协议 != None:
            请求['api']=探询.协议
        if 探询.密钥 != None:
            请求['apiKey']=探询.密钥
        应答=规格.操作.探询模型(探询.设置命名空间,请求)
        自身.忙=False
        if 应答['kind']=='refused':
            自身.失败=应答['message']
            自身.刷新()
            return
        找到=应答['models']
        if 规格.目录提供方 != None:
            自身.继承目录=目录结果(
                提供方=规格.目录提供方,模型=tuple(找到))
            自身.已读键=(规格.目录提供方,探询.设置命名空间)
        #一个都没列出就要求手动添加。目录里还没有的默认勾上
        if len(找到)==0:
            自身.失败='该提供商没有列出任何模型，请手动添加。'
            自身.刷新()
            return
        已知=set()
        for 模型 in 规格.模型列表:
            已知.add(文本自(模型,'id'))
        自身.查询=''
        自身.候选=tuple(找到)
        自身.已选=set()
        for 项 in 找到:
            if type(项) is not dict or 'id' not in 项:
                continue
            if 项['id'] not in 已知:
                自身.已选.add(项['id'])
        自身.刷新()

    def 可见候选(自身):
        '按查询过滤后的候选'
        候选=自身.候选
        if 候选 is None:
            return ()
        查询=自身.查询.strip().lower()
        if len(查询)==0:
            return 候选
        可见=[]
        for 项 in 候选:
            if type(项) is not dict:
                continue
            标识=项['id'] if 'id' in 项 else None
            名称=项['name'] if 'name' in 项 else None
            中标识=type(标识) is str and 查询 in 标识.lower()
            中名称=type(名称) is str and 查询 in 名称.lower()
            if 中标识 or 中名称:
                可见.append(项)
        return tuple(可见)

    def 全选着(自身,可见):
        '可见项是否已经全选'
        if len(可见)==0:
            return False
        for 项 in 可见:
            标识=项['id'] if 'id' in 项 else None
            if 标识 not in 自身.已选:
                return False
        return True

    def 改查询(自身,事件):
        '过滤候选。候选区每轮重建，这里只记词'
        自身.查询=事件.target.value

    def 切可见(自身,事件=None):
        '可见的全选或全部取消'
        可见=自身.可见候选()
        if 自身.全选着(可见) is True:
            自身.已选=set()
        else:
            下一=set(自身.已选)
            for 项 in 可见:
                下一.add(项.get('id'))
            自身.已选=下一
        自身.刷新()

    def 关候选(自身):
        '清掉候选和勾选'
        自身.候选=None
        自身.已选=set()
        自身.查询=''
        自身.刷新()

    def 计算勾选回调(自身,标识):
        '有就去掉，没有就加上'
        def 处理勾选(勾):
            '收到勾选态'
            if 标识 in 自身.已选:
                自身.已选.remove(标识)
            else:
                自身.已选.add(标识)
            自身.刷新()
        return 处理勾选

    def 采纳候选(自身,事件=None):
        '已有行保留用户改过的容量'
        候选=自身.候选
        if 候选 is None:
            return
        规格=读模型列表规格(自身.属性)
        按标识={}
        顺序=[]
        for 模型 in 规格.模型列表:
            标识=文本自(模型,'id')
            按标识[标识]=模型
            顺序.append(标识)
        for 项 in 候选:
            if type(项) is not dict:
                continue
            标识=项.get('id')
            if 标识 not in 自身.已选:
                continue
            if 标识 in 按标识:
                continue
            新={'id':标识}
            名称=项.get('name')
            if 名称 != None:
                新['name']=名称
            窗口=项.get('contextWindow')
            if 窗口 != None:
                新['contextWindow']=窗口
            上限=项.get('maxTokens')
            if 上限 != None:
                新['maxTokens']=上限
            输入=项.get('inputModalities')
            if 输入 != None:
                新['input']=list(输入)
            按标识[标识]=新
            顺序.append(标识)
        下一=[]
        for 标识 in 顺序:
            下一.append(按标识[标识])
        自身.候选=None
        自身.已选=set()
        自身.查询=''
        规格.变更(tuple(下一))
