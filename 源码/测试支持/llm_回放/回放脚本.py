'回放脚本：从会话夹具派生、覆盖文档的整替换或按索引补丁、占位替换'
from __future__ import annotations
lazy import json,os,re
lazy from ...模型后端.llm import 助手流工具
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from .异常 import 回放错误
lazy from .会话夹具 import 会话夹具工具,会话令牌模式

__all__=[
    '回放脚本工具',
]

回放分片类型=frozenset([
    'block-start','text-delta','reasoning-delta','tool-call-delta','block-end','usage','finish',
])
请求占位开='{{fromRequest:'
请求占位闭='}}'
会话令牌开='{{session:'

class 回放脚本工具:
    '会话日志到回放脚本的派生、覆盖解析与脚本占位替换。条目与分片是测试数据与线协议记录，保持原始键'

    @staticmethod
    def 派生回放脚本(事件列表:list)->list:
        '从已记录会话日志重建每 stream() 回放脚本'
        脚本=[]
        for 事件 in 事件列表:
            类型=事件['type']
            数据=事件['data']
            if 类型=='compaction/summary':
                if isinstance(数据,dict) and 数据.get('llmStreamCall') is True:
                    if 'rawOutput' not in 数据:
                        raise 回放错误('llm-replay：compaction/summary 标记了一次没有 rawOutput 的 LLM 流调用')
                    分片列表=[]
                    for 索引,块 in enumerate(数据['rawOutput']):
                        分片列表.append({'type':'block-start','index':索引,'blockType':块['type']})
                        分片列表.append({'type':'block-end','index':索引,'block':块})
                    if 数据.get('usage') is not None:
                        分片列表.append({'type':'usage','usage':数据['usage']})
                    分片列表.append({'type':'finish','reason':{'kind':'stop'}})
                    脚本.append({'kind':'chunks','chunks':分片列表})
                continue
            if 类型!='assistant/message' and 类型!='assistant/attempt':
                continue
            分片列表=[成员['chunk'] for 成员 in 助手流工具.展开助手流(数据.get('stream') or [])]
            if len(分片列表)==0:
                continue
            if 分片列表[-1].get('type')!='finish':
                raise 回放错误(
                    f"llm-replay: model call {数据.get('turn')}/{数据.get('step')} "
                    +'ended without a finish chunk (a thrown stream); '
                    +'this scenario needs a replay.override.json sidecar',
                )
            脚本.append({'kind':'chunks','chunks':分片列表})
        return 脚本

    @staticmethod
    def 收集字符串(值:object,输出:list):
        '按遍历顺序收集 JSON 兼容值的每个字符串叶子'
        if isinstance(值,str):
            输出.append(值)
            return
        if isinstance(值,list):
            for 项 in 值:
                回放脚本工具.收集字符串(项,输出)
            return
        if isinstance(值,dict):
            for 项 in 值.values():
                回放脚本工具.收集字符串(项,输出)

    @staticmethod
    def 解析请求占位(模式:str,语料:str)->str:
        '对照请求语料解析一个占位模式；最后一次匹配胜出'
        try:
            编译=re.compile(模式)
        except re.error as 错误:
            raise 回放错误(f'llm-replay: fromRequest 模式非法 {模式!r}: {错误}')
        末次=None
        for 匹配 in 编译.finditer(语料):
            末次=匹配
        if 末次 is None:
            raise 回放错误(f'llm-replay：fromRequest 模式 {模式!r} 在请求中没有匹配')
        return 末次.group(1) if 末次.lastindex else 末次.group(0)

    @staticmethod
    def 替换字符串占位(文本:str,语料:str)->str:
        '替换脚本字符串中的每个 {{fromRequest:<pattern>}}'
        结果=''
        游标=0
        while True:
            开=文本.find(请求占位开,游标)
            if 开==-1:
                return 结果+文本[游标:]
            闭=文本.find(请求占位闭,开+len(请求占位开))
            if 闭==-1:
                raise 回放错误(f'llm-replay：fromRequest 占位符在 {文本!r} 中没有闭合')
            while 闭+len(请求占位闭)<len(文本) and 文本[闭+len(请求占位闭)]=='}':
                闭+=1#连续右括号的最后两个才是占位结尾，模式可以以 {4} 这类量词收尾
            模式=文本[开+len(请求占位开):闭]
            结果+=文本[游标:开]+回放脚本工具.解析请求占位(模式,语料)
            游标=闭+len(请求占位闭)

    @staticmethod
    def 替换值占位(值:object,语料:str)->object:
        '深拷贝 JSON 兼容值并解析脚本占位'
        if isinstance(值,str):
            return 回放脚本工具.替换字符串占位(值,语料) if 请求占位开 in 值 else 值
        if isinstance(值,list):
            return [回放脚本工具.替换值占位(项,语料) for 项 in 值]
        if isinstance(值,dict):
            return {键:回放脚本工具.替换值占位(项,语料) for 键,项 in 值.items()}
        return 值

    @staticmethod
    def 解析脚本条目(条目:object,消息列表:object)->object:
        '对照实时请求解析 {{fromRequest:<regex>}} 占位'
        if 请求占位开 not in 紧凑json编码(条目):
            return 条目
        叶子=[]
        回放脚本工具.收集字符串(消息列表,叶子)
        return 回放脚本工具.替换值占位(条目,'\n'.join(叶子))

    @staticmethod
    def 物化会话令牌(条目:object,实时会话标识列表:list)->object:
        '用实时会话 id 替换 {{session:N}}'
        if 会话令牌开 not in 紧凑json编码(条目):
            return 条目
        def 替换(值:object)->object:
            '替换字符串中的会话令牌'
            if isinstance(值,str):
                def 一次(匹配:object)->str:
                    '按序取实时 id'
                    序=int(匹配.group(1))
                    实时=实时会话标识列表[序-1] if 序-1<len(实时会话标识列表) else None
                    if 实时 is None:
                        raise 回放错误(
                            f'llm-replay：会话令牌 {{{{session:{序}}}}} '
                            +'在该已记录会话绑定之前就被使用了'
                        )
                    return 实时
                return 会话令牌模式.sub(一次,值)
            if isinstance(值,list):
                return [替换(项) for 项 in 值]
            if isinstance(值,dict):
                return {键:替换(项) for 键,项 in 值.items()}
            return 值
        return 替换(条目)

    @staticmethod
    def 非法覆盖(文件:str,位置:str,细节:str):
        '抛出覆盖非法'
        raise 回放错误(f'llm-replay: invalid override {文件}: {位置} {细节}')

    @staticmethod
    def 读取分片列表(值:object,文件:str,位置:str)->list:
        '校验 StreamChunk 数组'
        if not isinstance(值,list):
            回放脚本工具.非法覆盖(文件,位置,'chunks 必须是数组')
        for 索引,分片 in enumerate(值):
            if (not isinstance(分片,dict) or not isinstance(分片.get('type'),str)
                    or 分片['type'] not in 回放分片类型):
                回放脚本工具.非法覆盖(文件,f'{位置}.chunks[{索引}]','必须是已知的 StreamChunk 类型')
        return 值

    @staticmethod
    def 恰好这些键(值:dict,键列表:list)->bool:
        '精确键检查'
        return set(值)==set(键列表)

    @staticmethod
    def 读取回放条目(值:object,文件:str,位置:str)->dict:
        '解析一个 ReplayEntry'
        if not isinstance(值,dict):
            回放脚本工具.非法覆盖(文件,位置,'必须是对象')
        种类=值.get('kind')

        #chunks 只接受 kind 和 chunks 两个字段
        if 种类=='chunks':
            if not 回放脚本工具.恰好这些键(值,['kind','chunks']):
                回放脚本工具.非法覆盖(文件,位置,'chunks 条目的字段无效')
            return {'kind':'chunks','chunks':回放脚本工具.读取分片列表(值['chunks'],文件,位置)}

        #throw 还要非空的 message 和 code。accepted 可以不给
        if 种类=='throw':
            已接受=值.get('accepted')
            键列表=['kind','chunks','message','code']+(['accepted'] if 已接受 is not None else [])
            if not 回放脚本工具.恰好这些键(值,键列表):
                回放脚本工具.非法覆盖(文件,位置,'throw 条目的字段无效')
            if not isinstance(值.get('message'),str) or 值['message']=='':
                回放脚本工具.非法覆盖(文件,位置,'message 必须是非空字符串')
            if not isinstance(值.get('code'),str) or 值['code']=='':
                回放脚本工具.非法覆盖(文件,位置,'code 必须是非空字符串')
            if 已接受 is not None and not isinstance(已接受,bool):
                回放脚本工具.非法覆盖(文件,位置,'accepted 必须是布尔')
            条目={
                'kind':'throw',
                'chunks':回放脚本工具.读取分片列表(值['chunks'],文件,位置),
                'message':值['message'],
                'code':值['code'],
            }
            if 已接受 is not None:
                条目['accepted']=已接受
            return 条目

        #hang 最多再带一个非空的 readyFile
        if 种类=='hang':
            就绪=值.get('readyFile')
            键列表=['kind']+(['readyFile'] if 就绪 is not None else [])
            if not 回放脚本工具.恰好这些键(值,键列表):
                回放脚本工具.非法覆盖(文件,位置,'hang 条目的字段无效')
            if 就绪 is not None and (not isinstance(就绪,str) or 就绪==''):
                回放脚本工具.非法覆盖(文件,位置,'readyFile 必须是非空字符串')
            return {'kind':'hang',**({'readyFile':就绪} if 就绪 is not None else {})}
        回放脚本工具.非法覆盖(文件,位置,f'has unknown kind {种类!r}')

    @staticmethod
    def 读取覆盖文档(值:object,文件:str)->object:
        '解析覆盖伴随文档：整份替换或按索引补丁'
        if isinstance(值,list):
            return [回放脚本工具.读取回放条目(条目,文件,f'entry {索引}') for 索引,条目 in enumerate(值)]
        if (not isinstance(值,dict) or not 回放脚本工具.恰好这些键(值,['patches'])
                or not isinstance(值.get('patches'),list)):
            回放脚本工具.非法覆盖(文件,'document','必须是 ReplayEntry[] 或 { patches: [...] }')
        补丁列表=[]
        for 索引,项 in enumerate(值['patches']):
            位置=f'patch {索引}'
            if not isinstance(项,dict) or not 回放脚本工具.恰好这些键(项,['at','entry']):
                回放脚本工具.非法覆盖(文件,位置,'必须恰好包含 at 和 entry')
            位置索引=项['at']
            if not isinstance(位置索引,int) or isinstance(位置索引,bool) or 位置索引<0:
                回放脚本工具.非法覆盖(文件,位置,'at 必须是非负整数')
            补丁列表.append({
                'at':位置索引,
                'entry':回放脚本工具.读取回放条目(项['entry'],文件,f'{位置}.entry'),
            })
        return {'patches':补丁列表}

    @staticmethod
    def 读取主夹具(配置:dict)->dict|None:
        '主 JSONL 存在且不是覆盖文件时解析'
        文件=配置['file']
        if not os.path.exists(文件) or 文件==配置.get('overrideFile'):
            return None
        with open(文件,'r',encoding='utf-8') as 句柄:
            return 会话夹具工具.解析会话夹具(句柄.read())

    @staticmethod
    def 从夹具派生脚本(配置:dict,夹具:dict|None)->list:
        '夹具缺席则失败'
        if 夹具 is None:
            raise 回放错误(f'llm-replay：找不到夹具：{配置["file"]} — 请先运行 `pnpm run test:snapshot:record`')
        return 回放脚本工具.派生回放脚本(夹具['events'])

    @staticmethod
    def 解析回放脚本(配置:dict,夹具:dict|None)->list:
        '有覆盖则整替换或按索引补丁'
        覆盖=配置.get('overrideFile')
        if 覆盖 is not None and os.path.exists(覆盖):
            with open(覆盖,'r',encoding='utf-8') as 句柄:
                文档=回放脚本工具.读取覆盖文档(json.loads(句柄.read()),覆盖)
            if isinstance(文档,list):
                return 文档
            脚本=回放脚本工具.从夹具派生脚本(配置,夹具)
            派生长度=len(脚本)
            见过的下标=set()
            for 补丁 in 文档['patches']:
                if 补丁['at']>派生长度:
                    raise 回放错误(
                        f"llm-replay: override patch index {补丁['at']} out of range "
                        +f'(derived script has {派生长度} call(s); == length appends): {覆盖}',
                    )
                if 补丁['at'] in 见过的下标:
                    raise 回放错误(f"llm-replay：覆盖补丁索引 {补丁['at']} 重复：{覆盖}")
                见过的下标.add(补丁['at'])
                if 补丁['at']==派生长度:
                    脚本.append(补丁['entry'])
                else:
                    脚本[补丁['at']]=补丁['entry']
            return 脚本
        return 回放脚本工具.从夹具派生脚本(配置,夹具)

    @staticmethod
    def 加载回放脚本(配置:dict)->list:
        '加载主会话的回放脚本'
        return 回放脚本工具.解析回放脚本(配置,回放脚本工具.读取主夹具(配置))

    @staticmethod
    def 加载会话脚本(配置:dict)->list:
        '按绑定顺序加载主与子脚本'
        主夹具=回放脚本工具.读取主夹具(配置)
        主条目=回放脚本工具.解析回放脚本(配置,主夹具)
        主头=主夹具 if 主夹具 is not None else {'id':'','createdAt':0}
        主={
            'recordedId':主头['id'],
            'createdAt':主头['createdAt'],
            'entries':主条目,
            'primary':True,
        }
        子项列表=[]
        for 子文件 in 配置.get('childFiles') or []:
            if not os.path.exists(子文件):
                raise 回放错误(f'llm-replay：找不到子夹具：{子文件} — 请重新录制该场景')
            with open(子文件,'r',encoding='utf-8') as 句柄:
                已解析=会话夹具工具.解析会话夹具(句柄.read())
            自有事件=已解析['events'][已解析['inheritedEventCount']:]
            子项列表.append({
                'recordedId':已解析['id'],
                'createdAt':已解析['createdAt'],
                'entries':回放脚本工具.派生回放脚本(自有事件),
                'primary':False,
            })
        子项列表.sort(key=回放脚本工具.子脚本排序键)
        return [主,*子项列表]

    @staticmethod
    def 子脚本排序键(项:dict)->tuple:
        '按创建时刻与录制 id 排序'
        return (项['createdAt'],项['recordedId'])

