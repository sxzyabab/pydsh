'选取和定位用的高亮框。框在对话外面，不改对话节点'
from __future__ import annotations

class 聊天高亮工具:
    '检查器高亮框的可见矩形与放置'
    @staticmethod
    def 可见聊天矩形(元素:object)->dict|None:
        '和滚动口、输入席以上的对话区域求交。完全在外面就没有矩形'
        矩形=元素.getBoundingClientRect()
        窗口=元素.ownerDocument.defaultView#元素所属的页面，句柄自带连接
        左界=max(0,矩形.left)
        右界=min(窗口.innerWidth,矩形.right)
        上界=max(0,矩形.top)
        下界=min(窗口.innerHeight,矩形.bottom)
        祖先节点=元素.parentElement
        while 祖先节点 is not None:
            if 祖先节点.matches('[data-conversation-scroll], [data-step-process-body]'):
                祖先盒=祖先节点.getBoundingClientRect()
                左界=max(左界,祖先盒.left)
                右界=min(右界,祖先盒.right)
                上界=max(上界,祖先盒.top)
                下界=min(下界,祖先盒.bottom)
                if 祖先节点.hasAttribute('data-conversation-scroll'):
                    输入席=祖先节点.querySelector(':scope > [data-composer-seat]')
                    if 输入席 is not None:
                        席盒=输入席.getBoundingClientRect()
                        if 席盒.height>0:
                            下界=min(下界,席盒.top)
            祖先节点=祖先节点.parentElement
        if 下界<=上界 or 右界<=左界:
            return None
        return {'left':左界,'top':上界,'width':右界-左界,'height':下界-上界}

    @staticmethod
    def 放置聊天高亮(覆盖:object,元素:object)->bool:
        '把检查器自己的固定层放到可见矩形上，不改对话盒子'
        矩形=聊天高亮工具.可见聊天矩形(元素)
        if 矩形 is None:
            return False
        覆盖.style.left=str(矩形['left'])+'px'
        覆盖.style.top=str(矩形['top'])+'px'
        覆盖.style.width=str(矩形['width'])+'px'
        覆盖.style.height=str(矩形['height'])+'px'
        return True
