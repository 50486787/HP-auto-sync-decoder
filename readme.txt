需要python，opencv和FFMPEG

修改“自动同步并解码映射到本地磁盘符的云端文件.ps1”里面的内容
# Bitvise 映射的驱动器号 (你实际访问的根)
$remote_drive = "I:"       

# 远程目标文件夹的路径，这是 Bitvise 驱动器 I: 后面跟的目录。
$sync_root_path = "I:\root\Untitled Folder" 

# 本地文件夹：用于存放同步过来的文件和最终解码的图片/视频
$local_dir = "C:\Users\qq504\Desktop\新建文件夹"  
