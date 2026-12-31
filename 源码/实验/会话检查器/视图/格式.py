'按类型生成横向预览，不改原始检查数据'
from __future__ import annotations

检查器预览上限=240#一行预览最多保留的字符数

class 检查器预览工具:
    '检查器表格与对话节点的有界预览'
    @staticmethod
    def 预览(原值:object,深度:int,隐藏根字段:tuple)->str:
        '把一层值收成短文本。过深只留长度，单独一个字段不再重复字段名'
        #字符串只留前 180 个字符；标量直接成文本
        if isinstance(原值,str):
            return 原值[:180]
        if 原值 is None or isinstance(原值,(bool,int,float)):
            return str(原值)
        if not isinstance(原值,(dict,list)):
            return str(原值)
        #过深的列表和对象只留规模
        if 深度>1:
            if isinstance(原值,list):
                return '['+str(len(原值))+']'
            return '{…}'
        #工具调用增量和推理增量只看指定字段
        限定=None
        if isinstance(原值,dict) and isinstance(原值.get('type'),str):
            if 原值['type']=='tool-call-delta':
                限定=('argumentsDelta',)
            elif 原值['type']=='reasoning-delta':
                限定=('text',)
        #顶层时间和表格已显示的列不进预览
        字段对=[]
        if isinstance(原值,dict):
            for 字段名,内容 in 原值.items():
                小写名=字段名.lower() if isinstance(字段名,str) else ''
                if 深度==0 and (小写名=='time' or 字段名 in 隐藏根字段):
                    continue
                if 限定 is None:
                    if 小写名 in ('type','seq','sequence'):
                        continue
                elif 字段名 not in 限定:
                    continue
                字段对.append((字段名,内容))
        #只剩一个字段就不再写字段名；否则最多拼五项
        if len(字段对)==1:
            return 检查器预览工具.预览(字段对[0][1],深度+1,隐藏根字段)
        片段=[]
        for 字段名,内容 in 字段对[:5]:
            片段.append(str(字段名)+': '+检查器预览工具.预览(内容,深度+1,隐藏根字段))
        return ' · '.join(片段)[:检查器预览上限]

    @staticmethod
    def 检查器预览(原值:object,隐藏根字段:tuple=())->str:
        '从第 0 层生成有界预览，省略类型、序号和顶层时间'
        return 检查器预览工具.预览(原值,0,隐藏根字段)
