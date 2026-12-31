'报告必须交回的 JSON。自定义侧重点也不能拿掉这些限制'
from __future__ import annotations
lazy import json,re
lazy from ..异常 import 记录无效

__all__=['报告文风','摘要解析工具']

解码=json.loads
围栏头=re.compile(r'^\s*```(?:json)?\s*\n')
围栏尾=re.compile(r'\n```\s*$')

报告文风=(
    '只写报告。用所要求的语言遵循 ASD-STE100 的清晰原则：'
    '普通用词、主动语态、自洽的句子。'
    '点明受影响的能力或问题、结果，以及对目标的影响。'
    '区分已核实的结果、检查中的发现、'
    '主张和计划。只用有依据的事实。\n'
    '说明这项工作发现或改变了什么。例如写「导入可能'
    '在未经确认时抹掉已保存的笔记。」只在计数能'
    '回答用户问题时给出计数，并说明它们度量的是什么。使用'
    '不看对话也能懂的名称。省略内部'
    '标识、行话、比喻和无关的实现细节。\n'
    '只返回 JSON：{"progress":["<结果与影响>","<证据>",'
    '"<剩余缺口或已决定的下一步>"],"uncertainties":[],'
    '"userActions":[]}。progress 用 1 到 4 条，有依据时通常 3 到 4 条。'
    '第一条必须能单独作为预览。后面的条目写证据、'
    '限制或已决定的下一步。汇总时保留不同的发现，'
    '合并重复的结果。\n'
    '每条是一行纯文本，最多 320 个字符；中文或日文最多 160'
    '个字符。uncertainties 里最多列两条有证据的未决决定。'
    '建议要标明是提议。userActions 里最多列两条'
    '用户现在可以并行做的有用动作。省略'
    '例行批准和智能体自己的工作。没有适用条目的组用空数组。'
)


class 摘要解析工具:
    '模型摘要文本的围栏剥离、JSON 解析与长度校验'
    @staticmethod
    def 解析摘要(文本:str,语言:str)->dict:
        '新报告用更短的句子。uncertainties 与 userActions 各限两条，比回放校验收得紧'
        紧凑=语言=='zh-CN' or 语言=='ja'
        上限=160 if 紧凑 else 320
        剥掉=围栏尾.sub('',围栏头.sub('',文本))
        try:
            值=解码(剥掉)
        except json.JSONDecodeError as 错误:
            raise 记录无效('摘要不是 JSON') from 错误
        if not isinstance(值,dict):
            raise 记录无效('摘要必须是对象')
        for 键 in 值:
            if 键 not in ('progress','uncertainties','userActions'):
                raise 记录无效('摘要有未知字段')
        return {
            'progress':摘要解析工具.行表(值.get('progress'),1,4,上限),
            'uncertainties':摘要解析工具.行表(值.get('uncertainties'),0,2,上限),
            'userActions':摘要解析工具.行表(值.get('userActions'),0,2,上限),
        }

    @staticmethod
    def 行表(值:object,下限:int,条数上限:int,字数上限:int)->list:
        '一行一句，不要换行和反引号'
        if not isinstance(值,list) or len(值)<下限 or len(值)>条数上限:
            raise 记录无效('摘要条数超出范围')
        结果=[]
        for 项 in 值:
            if not isinstance(项,str):
                raise 记录无效('摘要条目必须是字符串')
            文本=项.strip()
            if len(文本)<1 or len(文本)>字数上限 or '\n' in 文本 or '`' in 文本:
                raise 记录无效('使用不含换行或代码的纯文本')
            结果.append(文本)
        return 结果
