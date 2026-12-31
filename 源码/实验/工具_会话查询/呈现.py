'模型文本渲染与通用工具调用呈现'
from __future__ import annotations
lazy import json
lazy from ...工具.时间 import 时间文本工具
lazy from ...内核.会话 import 会话事件
lazy from ...会话检索.会话查询 import 事件文本抽取
lazy from .工作区访问 import 工作区访问工具

class 查询呈现工具:
    '会话查询工具的模型文本与调用卡片'
    @staticmethod
    def 可用性文本(记录:object)->str:
        '渲染可用性标签'
        标签=[]
        if 记录.是否活会话:
            标签.append('live')
        if 记录.已持久:
            标签.append('persisted')
        return ', '.join(标签) if len(标签)>0 else 'unavailable'

    @staticmethod
    def 序号列表(序号值列表:list)->str:
        '序号列表'
        return 'none' if len(序号值列表)==0 else ', '.join(str(序号) for 序号 in 序号值列表)

    @staticmethod
    def 格式化空会话搜索()->str:
        '空跨会话检索'
        return 'No prior session matches found.'

    @staticmethod
    def 格式化会话搜索(集合:dict,标题表:dict,授权父集合:object)->str:
        '渲染跨会话检索结果'
        if len(集合['items'])==0:
            return 查询呈现工具.格式化空会话搜索()
        文本行=['Session search results ('+str(len(集合['items']))+'):']
        for 下标,命中 in enumerate(集合['items']):
            会话头=命中.会话头
            父会话=会话头['parentSession'] if 'parentSession' in 会话头 else None
            if 父会话 is None:
                父文本='root'
            elif 父会话 in 授权父集合:
                父文本=父会话
            else:
                父文本='[outside workspace]'
            最佳=命中.最佳命中
            文本行.extend(['',' '+str(下标+1)+'. Session '+会话头['id']+' — '+工作区访问工具.标题文本(标题表[会话头['id']]),
                '   Created: '+时间文本工具.毫秒转Z结尾文本(会话头['createdAt']),
                '   Parent: '+str(父文本),
                '   Availability: '+查询呈现工具.可用性文本(命中),
                '   Best match: seq '+str(最佳.序号)+' | '+最佳.类型+' | '+最佳.表面+' | '+时间文本工具.毫秒转Z结尾文本(最佳.时间),
                '   Snippet: '+最佳.摘要,
            ])
        if 集合['capped']:
            文本行.extend(['','Result cap reached. Narrow the query or add filters to find additional matches.'])
        return '\n'.join(文本行)

    @staticmethod
    def 格式化事件搜索(会话号:object,标题:dict,集合:dict)->str:
        '渲染会话内事件检索'
        文本行=['Session '+str(会话号)+' — '+工作区访问工具.标题文本(标题)]
        if len(集合['items'])==0:
            文本行.extend(['','No prior event matches found.'])
            return '\n'.join(文本行)
        文本行.extend(['','Event search results ('+str(len(集合['items']))+'):'])
        for 下标,命中 in enumerate(集合['items']):
            文本行.extend([
                str(下标+1)+'. seq '+str(命中.序号)+' | '+命中.类型+' | '+命中.表面+' | '+时间文本工具.毫秒转Z结尾文本(命中.时间),
                '   Snippet: '+命中.摘要,
            ])
        if 集合['capped']:
            文本行.extend(['','Result cap reached. Narrow the query or add filters to find additional matches.'])
        return '\n'.join(文本行)

    @staticmethod
    def 渲染后代(文本行:list,节点列表:list,标题表:dict):
        '把可见后代树写进行列'
        for 后代项 in 工作区访问工具.遍历后代(节点列表):
            缩进='  '*后代项['depth']
            if 后代项['node'] is None:
                文本行.append(缩进+'- [outside workspace subtree]')
                continue
            记录=后代项['node']['record']
            文本行.append(缩进+'- '+记录.会话头['id']+' — '+工作区访问工具.标题文本(标题表[记录.会话头['id']])+' | '+时间文本工具.毫秒转Z结尾文本(记录.会话头['createdAt'])+' | '+查询呈现工具.可用性文本(记录))

    @staticmethod
    def 格式化会话谱系(谱系:object,祖先列表:list,祖先边界:bool,后代列表:list,标题表:dict)->str:
        '渲染会话谱系'
        目标头=谱系.目标.会话头
        文本行=[
            'Session '+目标头['id']+' — '+工作区访问工具.标题文本(标题表[目标头['id']]),
            'Created: '+时间文本工具.毫秒转Z结尾文本(目标头['createdAt']),
            'Availability: '+查询呈现工具.可用性文本(谱系.目标),
            '','Ancestors (nearest first):',
        ]
        if len(祖先列表)==0 and not 祖先边界:
            文本行.append('- none (target is a root session)')
        for 记录 in 祖先列表:
            会话头=记录.会话头
            文本行.append('- '+会话头['id']+' — '+工作区访问工具.标题文本(标题表[会话头['id']])+' | '+时间文本工具.毫秒转Z结尾文本(会话头['createdAt'])+' | '+查询呈现工具.可用性文本(记录))
        if 祖先边界:
            文本行.append('- [outside workspace boundary]')
        文本行.extend(['','Descendants:'])
        if len(后代列表)==0:
            文本行.append('- none')
        else:
            查询呈现工具.渲染后代(文本行,后代列表,标题表)
        return '\n'.join(文本行)

    @staticmethod
    def 格式化事件追踪(会话号:object,标题:dict,追踪:object)->str:
        '渲染事件关系追踪'
        目标=追踪.目标
        替换者=追踪.替换者 if 追踪.有替换者 else 'none'
        return '\n'.join([
            'Session '+str(会话号)+' — '+工作区访问工具.标题文本(标题),
            'Target: seq '+str(目标.序号)+' | '+目标.类型+' | '+目标.表面+' | '+时间文本工具.毫秒转Z结尾文本(目标.时间),
            'Replaced by: '+str(替换者),
            'Replacement chain: '+查询呈现工具.序号列表(追踪.替换链),
            'Events replaced by target: '+查询呈现工具.序号列表(追踪.被替换序号),
            'Events cited directly as sources: '+查询呈现工具.序号列表(追踪.来源序号),
            'Direct derived events: '+查询呈现工具.序号列表(追踪.派生序号),
        ])

    @staticmethod
    def 格式化邻域事件(事件:dict)->str:
        '渲染相邻事件摘要'
        文本=事件文本抽取.抽取(会话事件.从原始(事件))
        文本行='- seq '+str(事件['seq'])+' | '+事件['type']+' | '+时间文本工具.毫秒转Z结尾文本(事件['time'])
        if len(文本)==0:
            return 文本行+' | (no semantic text)'
        return 文本行+'\n  '+文本.replace('\n','\n  ')

    @staticmethod
    def 格式化事件读取(会话号:object,标题:dict,窗口:dict)->str:
        '渲染带邻域的事件读取'
        目标序号=窗口['target']['seq']
        前方事件=[事件 for 事件 in 窗口['events'] if 事件['seq']<目标序号]
        后方事件=[事件 for 事件 in 窗口['events'] if 事件['seq']>目标序号]
        文本行=[
            'Session '+str(会话号)+' — '+工作区访问工具.标题文本(标题),
            'Target event seq '+str(目标序号)+':',
            '```json',
            json.dumps(窗口['target'],ensure_ascii=False,separators=(',',':'),allow_nan=False,indent=2),
            '```',
        ]
        if len(前方事件)>0:
            文本行.extend(['','Before:']+[查询呈现工具.格式化邻域事件(事件) for 事件 in 前方事件])
        if len(后方事件)>0:
            文本行.extend(['','After:']+[查询呈现工具.格式化邻域事件(事件) for 事件 in 后方事件])
        return '\n'.join(文本行)

    @staticmethod
    def 呈现会话搜索调用(参数:dict)->dict:
        '搜索卡'
        return {'card':'generic','kind':'search','title':'搜索先前会话','rawInput':参数['query']}

    @staticmethod
    def 呈现事件搜索调用(参数:dict)->dict:
        '搜索卡'
        return {'card':'generic','kind':'search','title':'搜索会话事件','rawInput':参数['query']}

    @staticmethod
    def 呈现会话谱系调用(参数:dict)->dict:
        '读取卡'
        if 'session_id' not in 参数 or 参数['session_id'] is None:
            return {'card':'generic','kind':'read','title':'追踪当前会话'}
        return {'card':'generic','kind':'read','title':'追踪会话 '+str(参数['session_id']),'rawInput':参数['session_id']}

    @staticmethod
    def 呈现事件目标调用(动作:str,参数:dict)->dict:
        '事件卡'
        输入={'seq':参数['seq']}
        if 'session_id' in 参数 and 参数['session_id'] is not None:
            输入['session_id']=参数['session_id']
        return {'card':'generic','kind':'read','title':动作+' '+str(参数['seq']),'rawInput':输入}
