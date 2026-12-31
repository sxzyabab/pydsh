'聊天视图的只读形状与读规格。份额只在这里读一次，渲染只读字段'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from urllib.parse import quote
lazy from .....工具.工作区路径 import 工作区路径工具
lazy from ...约定.组树 import 组树位置
lazy from ..行与项.回合轨条目 import 回合轨工具

__all__=[
    '聊天视图字段读取','输入观察','输入观察读取',
    '聊天视图规格','聊天视图规格读取',
]


class 聊天视图字段读取:
    '外部快照的字段收窄与节点读取'
    @staticmethod
    def 取字段(记录:object,键:object)->object:
        '普通对象按存在键取值。缺席给 None'
        if type(记录) is dict and 键 in 记录:
            return 记录[键]
        return None

    @staticmethod
    def 记录对象(值:object)->dict:
        '不是记录时给空表。外部快照只在这里收窄'
        if type(值) is dict:
            return 值
        return {}

    @staticmethod
    def 取节点(节点表:object,键:object)->object:
        '节点存储里按键取值。缺席给 None'
        if 节点表 is None or 键 is None:
            return None
        取=getattr(节点表,'get',None)
        if callable(取):
            return 取(键)
        return None

    @staticmethod
    def 打开失败说明(错误:object,回退:str)->str:
        '宿主拒绝打开文件时用它的消息。空消息用回退说明'
        try:
            消息=错误.message
        except AttributeError:
            消息=''
        if type(消息) is not str or 消息=='':
            消息=str(错误)
        if 消息=='':
            return 回退
        return 消息

    @staticmethod
    def 文件媒体(基址:object,路径:str)->str|None:
        '绝对路径走文件接口'
        if (not str(基址).startswith('http:')
                and not str(基址).startswith('https:')
                and not str(基址).startswith('dsh-app://app/')):
            return None
        if not 工作区路径工具.是否绝对工作区路径(路径):
            return None
        if 路径.startswith('//') or 路径.startswith('\\\\'):
            return None
        return str(基址).rstrip('/')+'/api/file?path='+quote(路径,safe='')


@数据类(frozen=True)
class 输入观察:
    '已经落进转录的调用号，以及最后一条输入所在回合'
    已转录调用号:frozenset=frozenset()
    最后回合:object=None


class 输入观察读取:
    '已落进转录的输入调用号'
    @staticmethod
    def 观察到的输入(顺序:object,节点表:object)->输入观察:
        '只读一次节点存储，收成 rpc 集合与最后输入回合'
        见到=set()
        最后回合=None
        for 键 in 顺序 if type(顺序) in (list,tuple) else []:
            节点=聊天视图字段读取.取节点(节点表,键)
            if type(节点) is not dict or not 组树位置.在该层或更外(节点,'input'):
                continue
            位置=聊天视图字段读取.记录对象(聊天视图字段读取.取字段(节点,'location'))
            if 聊天视图字段读取.取字段(位置,'kind') in ('turn','step'):
                回合=聊天视图字段读取.取字段(位置,'turn')
                if type(回合) is dict and 'turn' in 回合:
                    最后回合=回合['turn']
            数据=聊天视图字段读取.记录对象(聊天视图字段读取.取字段(节点,'data'))
            来源=聊天视图字段读取.取字段(数据,'source')
            if type(来源) is dict and 聊天视图字段读取.取字段(来源,'kind')=='user':
                rpc=聊天视图字段读取.取字段(来源,'rpcId')
                if type(rpc) is str:
                    见到.add(rpc)
        return 输入观察(已转录调用号=frozenset(见到),最后回合=最后回合)


@数据类(frozen=True)
class 聊天视图规格:
    '''聊天视图的只读形状。
    聊天目标 交出顺序、节点与导航，还没有快照时都为空；

    对话绑定 缺席或没有 chat 分组时按顺序逐节点成条；
    呈现 缺席时按不推迟、无转录模式处理；
    会话 缺席时按不在跑、已打开、没有历史错误处理；
    会话面 的列表里没有这一行时没有工作目录。
    '''
    顺序:tuple=()
    条目:tuple=()
    导航项:tuple=()
    回合轨:tuple=()
    推迟完成:bool=False
    转录模式:object=None
    工作目录:object=None
    在跑:bool=False
    打开态:object=None
    历史加载错误:object=None
    还有:bool=False
    正加载:bool=False
    待定:tuple=()
    观察:object=None
    首序:object=None
    尾键:object=None
    尾是用户:bool=False
    插话号:object=None
    提交号:object=None
    存储:object=None
    渲染槽:object=None
    工厂槽:object=None
    打开文件:object=None
    外链:object=None
    载图:object=None
    文件提及:object=None
    检查调用:object=None
    分叉:object=None
    加载更早:object=None
    加载到:object=None


class 聊天视图规格读取:
    '聊天视图份额的归一'
    @staticmethod
    def 读聊天视图规格(属性:dict)->聊天视图规格:
        '份额只在这里读一次，渲染只读字段'
        #先读聊天目标快照，再决定条目是分组还是逐节点
        聊天目标=属性.get('聊天目标')
        快照=聊天目标.取快照() if 聊天目标 is not None else {}
        顺序=聊天视图字段读取.取字段(快照,'order')
        顺序=tuple(顺序) if type(顺序) is list else ()
        节点表=聊天视图字段读取.取字段(快照,'nodes')
        导航=聊天视图字段读取.取字段(快照,'navigation')
        导航项=[]
        if 导航 is not None:
            try:
                原项=list(导航.items())
            except (AttributeError,TypeError):
                原项=[]
            for 项 in 原项:
                if type(项) is tuple and len(项)>=2:
                    导航项.append(项[1])
                else:
                    导航项.append(项)
        对话绑定=属性.get('对话绑定')
        分组=None
        if 对话绑定 is not None:
            会话快照=对话绑定.读快照()
            视图=None if 会话快照 == None else 会话快照.视图面
            if 视图 is not None:
                try:
                    组=视图.grouped('chat')
                except (AttributeError,TypeError):
                    组=None
                if type(组) is dict:
                    候选=聊天视图字段读取.取字段(组,'entries')
                    if type(候选) in (list,tuple):
                        分组=list(候选)
        if 分组 is None:
            条目=tuple({'kind':'node','key':键} for 键 in 顺序)
        else:
            条目=tuple(分组)

        #呈现、投影、会话面和会话各读一次快照
        呈现源=属性.get('呈现')
        推迟完成=False
        转录模式=None
        if 呈现源 is not None:
            政策=呈现源.读快照()
            推迟完成=政策.收起时机=='next-input'
            转录模式=政策.模式
        投影=属性.get('投影')
        大纲=None
        收件=None
        if 投影 is not None:
            大纲=投影.面('turnOutline').取快照()
            收件=投影.面('inbox').取快照()
        轨=回合轨工具.合并回合轨条目(导航项,大纲)
        会话面=属性.get('会话面')
        工作目录=None
        if 会话面 is not None:
            列表=会话面.list.取快照()
            按标识=聊天视图字段读取.取字段(聊天视图字段读取.记录对象(列表),'byId')
            记录=聊天视图字段读取.取字段(聊天视图字段读取.记录对象(按标识),属性.get('会话标识'))
            工作目录=聊天视图字段读取.取字段(聊天视图字段读取.记录对象(记录),'cwd')
        会话源=属性.get('会话')
        在跑=False
        打开态=None
        历史错=None
        还有=False
        正加载=False
        待提交=()
        if 会话源 is not None:
            会话快照=会话源.读快照()
            if 会话快照 != None:
                在跑=bool(会话快照.正在运行)
                打开态=会话快照.打开状态
                历史错=会话快照.打开错误
                还有=bool(会话快照.还有更早)
                正加载=bool(会话快照.正在加载更早)
                待提交=tuple(会话快照.待提交)

        #插话与未转录提交合成待定；其中出现转录排位就取消推迟
        插话=[]
        if type(收件) is dict and 'next-step' in 收件:
            消息列=收件['next-step']
            if type(消息列) is list:
                for 消息 in 消息列:
                    来源=聊天视图字段读取.取字段(聊天视图字段读取.记录对象(消息),'source')
                    if 聊天视图字段读取.取字段(聊天视图字段读取.记录对象(来源),'kind')=='user':
                        插话.append(消息)
        观察=输入观察读取.观察到的输入(顺序,节点表)
        可见提交=[]
        for 提交 in 待提交:
            if type(提交) is not dict:
                continue
            排位=聊天视图字段读取.取字段(提交,'placement')
            号=聊天视图字段读取.取字段(提交,'requestId')
            if 排位!='queued' and 号 not in 观察.已转录调用号:
                可见提交.append(提交)
        本地={}
        for 提交 in 可见提交:
            本地[聊天视图字段读取.取字段(提交,'requestId')]=提交
        本地号=set()
        for 提交 in 待提交:
            if type(提交) is dict and 聊天视图字段读取.取字段(提交,'placement')!='queued':
                号=聊天视图字段读取.取字段(提交,'requestId')
                if 号 is not None:
                    本地号.add(号)
        待定输入=[]
        for 项 in 插话:
            来源=聊天视图字段读取.取字段(聊天视图字段读取.记录对象(项),'source')
            if 聊天视图字段读取.取字段(聊天视图字段读取.记录对象(来源),'kind')!='user' \
                    or 聊天视图字段读取.取字段(聊天视图字段读取.记录对象(来源),'rpcId') is None:
                待定输入.append(项)
                continue
            rpc=来源['rpcId']
            if rpc in 本地:
                待定输入.append(本地.pop(rpc))
            elif rpc not in 本地号:
                待定输入.append(项)
        for 提交 in 本地.values():
            待定输入.append(提交)
        推迟收=推迟完成
        for 项 in 待定输入:
            if type(项) is dict and 'requestId' in 项 \
                    and 聊天视图字段读取.取字段(项,'placement')=='transcript':
                推迟收=False
                break

        #首尾节点和最新插话号最后写入规格
        首键=顺序[0] if len(顺序)>0 else None
        首序=None
        首节点=聊天视图字段读取.取节点(节点表,首键)
        if type(首节点) is dict:
            首序=聊天视图字段读取.取字段(首节点,'anchorSeq')
        尾键=顺序[-1] if len(顺序)>0 else None
        尾是用户=False
        尾节点=聊天视图字段读取.取节点(节点表,尾键)
        if type(尾节点) is dict:
            尾是用户=聊天视图字段读取.取字段(尾节点,'kind')=='user'
        最新插话=None
        下标=len(待定输入)-1
        while 下标>=0:
            项=待定输入[下标]
            if type(项) is dict and 'source' in 项:
                最新插话=项
                break
            下标-=1
        插话号=None
        if type(最新插话) is dict:
            来源=聊天视图字段读取.记录对象(聊天视图字段读取.取字段(最新插话,'source'))
            if 聊天视图字段读取.取字段(来源,'kind')=='user' and 聊天视图字段读取.取字段(来源,'rpcId') is not None:
                插话号=来源['rpcId']
            else:
                插话号=聊天视图字段读取.取字段(最新插话,'id')
        提交号=None
        if len(可见提交)>0:
            提交号=聊天视图字段读取.取字段(可见提交[-1],'requestId')
        return 聊天视图规格(
            顺序=顺序,
            条目=条目,
            导航项=tuple(导航项),
            回合轨=轨,
            推迟完成=推迟收,
            转录模式=转录模式,
            工作目录=工作目录,
            在跑=在跑,
            打开态=打开态,
            历史加载错误=历史错,
            还有=还有,
            正加载=正加载,
            待定=tuple(待定输入),
            观察=观察,
            首序=首序,
            尾键=尾键,
            尾是用户=尾是用户,
            插话号=插话号,
            提交号=提交号,
            存储=属性.get('存储'),
            渲染槽=属性.get('renderSlot'),
            工厂槽=属性.get('renderFactorySlot'),
            打开文件=属性.get('openFile'),
            外链=属性.get('openExternalLink'),
            载图=属性.get('loadImage'),
            文件提及=属性.get('fileMentions'),
            检查调用=属性.get('inspectCall'),
            分叉=属性.get('forkAt'),
            加载更早=属性.get('loadOlder'),
            加载到=属性.get('loadThrough'),
        )

