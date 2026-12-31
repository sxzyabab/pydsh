'配置转储：把各层补丁组合后的条目渲染成 YAML 或 JSON'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os,re,copy,sys
lazy from ....依赖.include import 应用插件补丁 as 应用条目补丁,读取配置文件,写出yaml配置,写出json配置,配置文件错误
lazy from ....基础设施.通用工具 import 紧凑json编码
lazy from ..异常 import 启动错误

__all__=['渲染配置转储','分组转储']

def 渲染配置转储(二进制名:str,绝对配置路径:str,各层:list,警告:可调用|None=None)->str:
    '按启动会挂上的方式组合条目并渲染。配置文件只解码，顶层列表在这里核'
    if 警告 is None:
        def 写警告(警告行:str):
            '写标准错误并换行'
            sys.stderr.write(警告行+'\n')
        警告=写警告
    #按扩展名读基文件，顶层必须是条目数组。
    格式='JSON' if os.path.splitext(绝对配置路径)[1].lower()=='.json' else 'YAML'
    try:
        解析=读取配置文件(绝对配置路径)
    except 配置文件错误 as 错误:
        raise 启动错误(f'{二进制名}：读取配置失败 {绝对配置路径}：{错误.__cause__}')
    if not isinstance(解析,list):
        raise 启动错误(二进制名+'：配置 '+绝对配置路径+' 必须是条目的顶层 '+格式+' 数组')
    基标签=os.path.basename(绝对配置路径)
    基=解析
    def 层补丁(补丁层:dict)->list:
        '取出一层补丁列表'
        if 'patches' not in 补丁层 or 补丁层['patches'] is None:
            return []
        return 补丁层['patches']
    def 层标签(当前层:dict)->str:
        '一层标签'
        return 当前层['label']
    def 快照(计数:int,警告列表:list)->list:
        '应用到前缀层'
        展平=copy.deepcopy([补丁 for 补丁层 in 各层[:计数] for 补丁 in 层补丁(补丁层)])
        def 记警告(消息:str,*参数:object):
            '展开 %C'
            下标=[0]
            def 替(匹配:object)->str:
                '取下一参数'
                值=参数[下标[0]] if 下标[0]<len(参数) else None
                下标[0]=下标[0]+1
                return 紧凑json编码(值)
            警告列表.append(re.sub(r'%C',替,消息))
        return 应用条目补丁(基,展平,记警告)

    #逐层做前缀快照，新出现或改写的行记到出处。
    上一=基
    上一警告=[]
    出处=[{'origin':基标签,'patchedBy':[]} for _ in 基]
    组合后条目=基
    for 计数 in range(1,len(各层)+1):
        当前层=各层[计数-1]
        警告列表=[]
        组合后条目=快照(计数,警告列表)
        for 警告行 in 警告列表[len(上一警告):]:
            警告(二进制名+': ['+层标签(当前层)+'] '+警告行)
        之前=[紧凑json编码(条,True) for 条 in 上一]
        for 下标 in range(len(组合后条目)):
            if 下标>=len(之前):
                出处.append({'origin':层标签(当前层),'patchedBy':[]})
            elif 紧凑json编码(组合后条目[下标],True)!=之前[下标]:
                出处[下标]['patchedBy'].append(层标签(当前层))
        上一=组合后条目
        上一警告=警告列表

    #入口是 json 就整份输出 json，否则按出处分段。
    if 格式=='JSON':
        文本=写出json配置(组合后条目)
        return 文本 if 文本.endswith('\n') else 文本+'\n'
    return 分组转储(组合后条目,出处)

def 分组转储(组合后条目:list,出处:list)->str:
    '把组合后的行按连续段分组。出处条目是 dict'
    行列表=[]
    当前标签=None
    组=[]
    def 冲掉():
        '冲掉当前段'
        nonlocal 组,当前标签
        if 当前标签 is None or len(组)==0:
            return
        行列表.append('# == '+当前标签)
        行列表.append(写出yaml配置(组).rstrip())#段 YAML，写出只走专门函数
        组=[]
    for 下标 in range(len(组合后条目)):
        记录=出处[下标]
        补丁方=记录['patchedBy'] if 'patchedBy' in 记录 else []
        if len(补丁方)==0:
            标签=记录['origin']
        else:
            标签=记录['origin']+', patched by '+', '.join(补丁方)
        if 标签!=当前标签:
            冲掉()
            当前标签=标签
        组.append(组合后条目[下标])
    冲掉()
    return '\n'.join(行列表)+'\n'
