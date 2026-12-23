'实时折叠时保住看见的那一行，空出来的视口留在全部数据行后面'
from __future__ import annotations

检查器行高=30#表头和数据行的固定高度，单位是 CSS 像素

class 检查器表格布局:
    '可见数据行、折叠后的滚动位置，以及为了不跳动而留下的底部空白'
    def __init__(自身,层级:object,先前:object=None,视口:dict|None=None,滚动锚:dict|None=None):
        '先前只在不是手动展开时传入。滚动锚是刚点的那一行在视口里的位置'
        if 视口 is None:
            视口={'offset':0,'height':0}
        自身.层级=层级
        自身.行下标={}
        for 行号,记录行 in enumerate(层级.可见行):
            自身.行下标[记录行['key']]=行号
        自身.虚拟项=[]
        for 行号,记录行 in enumerate(层级.可见行):
            自身.虚拟项.append({'key':记录行['key'],'rowIndex':行号,'row':记录行,'size':检查器行高})

        #可见行变少，且有一块从开到合时，这次要保住锚
        自身.保留折叠=False
        if 先前 is not None and len(层级.可见行)<len(先前.层级.可见行):
            for 记录行 in 层级.可见行:
                if 记录行.get('disclosure')!='closed':
                    continue
                旧号=先前.行下标.get(记录行['key'],-1)
                if 旧号<0 or 旧号>=len(先前.层级.可见行):
                    continue
                if 先前.层级.可见行[旧号].get('disclosure')=='open':
                    自身.保留折叠=True
                    break

        #点中的行还在就停在原视口位置，否则按上一份视口推
        锚号=None if 滚动锚 is None else 自身.行下标.get(滚动锚['key'])
        if 滚动锚 is not None and 锚号 is not None:
            自身.滚动偏移=max(0,(锚号+1)*检查器行高-滚动锚['top'])
        elif 自身.保留折叠 and 先前 is not None:
            自身.滚动偏移=自身.锚偏移(先前,视口['offset'])
        else:
            自身.滚动偏移=None

        #高度不够盖住视口时，多出来的空白留在数据后面
        自然=(len(自身.虚拟项)+1)*检查器行高
        if 自身.滚动偏移 is None:
            最小=0 if 先前 is None else 先前.最小范围
        else:
            先前最小=0 if 先前 is None else 先前.最小范围
            最小=max(自身.滚动偏移+视口['height'],先前最小+自身.滚动偏移-视口['offset'])
        if 最小>自然:
            自身.最小范围=最小
        else:
            自身.最小范围=0
        自身.底边距=max(0,自身.最小范围-自然)

    def 粘性下标(自身,项下标:int)->list:
        '表头之下要钉住的祖先下标'
        return 自身.层级.粘性下标(项下标)#层级已经算过

    def 偏移处粘性下标(自身,偏移:int)->list:
        '当前滚动位置上，从外到内还钉着的祖先'
        结果=[]
        if len(自身.虚拟项)==0:
            return 结果
        首下标=max(0,int(偏移/检查器行高))
        while len(结果)<len(自身.虚拟项):
            候选=min(len(自身.虚拟项)-1,首下标+len(结果))
            祖先=自身.粘性下标(候选)
            if len(结果)>=len(祖先):
                break
            下一=祖先[len(结果)]
            一致=True
            for 层序,已有 in enumerate(结果):
                if 层序>=len(祖先) or 祖先[层序]!=已有:
                    一致=False
                    break
            if not 一致:
                break
            结果.append(下一)
        return 结果

    def 锚偏移(自身,先前:object,偏移:int)->int:
        '合上之后，尽量还停在原来看见的那一行或它的祖先'
        if len(先前.虚拟项)==0:
            return 0
        首下标=max(0,min(len(先前.虚拟项)-1,int(偏移/检查器行高)))
        粘性=先前.偏移处粘性下标(偏移)
        下标=min(len(先前.虚拟项)-1,首下标+len(粘性))
        记录行=先前.虚拟项[下标]['row']
        留下=自身.行下标.get(记录行['key'])
        if 留下 is not None:
            return max(0,偏移+(留下-下标)*检查器行高)
        #返回值外层在前，从末尾才是最近的祖先
        祖先=先前.粘性下标(下标)
        层序=len(祖先)-1
        while 层序>=0:
            祖先行=先前.虚拟项[祖先[层序]]['row']
            下一=自身.行下标.get(祖先行['key'])
            if 下一 is not None:
                return max(0,(下一-层序)*检查器行高)
            层序=层序-1
        return 0
