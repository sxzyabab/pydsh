'打包的腾讯会议入口技能与上游指南钉'
import os

__all__=['入口路径','腾讯会议技能集']

入口路径=os.path.join(os.path.dirname(__file__),'技能','tencent-meeting','SKILL.md')

腾讯会议技能集={
    'repository':'TencentCloud/tencentmeeting-cli',
    'commit':'e631b355da2b001d24b82f453b65d96f39c59865',
    'directory':'skills/tmeet-skill',
    'exclude':['skills/tmeet-skill/scripts/agent_init.py'],
    'license':'LICENSE',
    'bytes':181429,
    'sha256':'9bbdf81af17a49e1610063acd2a29f274313411e64a91e028588e3feb55bb7db',
}
