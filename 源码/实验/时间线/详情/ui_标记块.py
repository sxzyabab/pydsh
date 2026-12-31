'把详情里的文本按空行拆成段。代码围栏保持原样'
from __future__ import annotations
lazy from pywebbridge.元素 import div,p,pre
lazy from ..样式_时间线 import 样式模块

__all__=['标记块视图']


class 标记块视图:
    '文本空行分段与代码围栏的界面构造'
    @staticmethod
    def 生成(文本:str)->object:
        '没有单独的 markdown 库。空行分段，围栏里的内容用等宽块'
        子节点=[]
        剩余=文本
        while len(剩余)>0:
            起点=剩余.find('```')
            if 起点<0:
                子节点.extend(标记块视图.段落(剩余))
                break
            if 起点>0:
                子节点.extend(标记块视图.段落(剩余[:起点]))
            结束=剩余.find('```',起点+3)
            if 结束<0:
                子节点.append(pre({},剩余[起点+3:]))
                break
            内容=剩余[起点+3:结束]
            换行=内容.find('\n')
            if 换行>=0:
                内容=内容[换行+1:]
            子节点.append(pre({},内容))
            剩余=剩余[结束+3:]
        return div({'class':'timeline-markdown','data-dsh-css':样式模块},*子节点)

    @staticmethod
    def 段落(文本:str)->list:
        '按空行拆。空段丢掉'
        段们=[]
        for 段 in 文本.split('\n\n'):
            段=段.strip()
            if 段=='':
                continue
            段们.append(p({},段))
        return 段们
