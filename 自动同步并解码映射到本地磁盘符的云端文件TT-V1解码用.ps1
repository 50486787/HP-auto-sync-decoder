# ============================================
# Configuration (精简配置 - 纯本地监控)
# ============================================
# 本地文件夹 (要处理的文件所在目录)
$local_dir = "G:\TT_decode_img\251128"

# Python 解码脚本路径
$decoder_script = Join-Path -Path $PSScriptRoot -ChildPath "decoder_tt_v1.py"

# 同步时间间距
$sleep_time = 10

# 要处理的文件扩展名：PNG
$target_extension = ".png"

# ============================================
# Initialization
# ============================================
# 用于跟踪已处理文件名称的列表 (存储文件名)
$processed_files = New-Object System.Collections.ArrayList

Write-Host "Local PNG Decoder Initializing. Monitoring directory: ${local_dir}"


# ============================================
# Main Logic Loop
# ============================================
while ($true) {
    Write-Host "====== $(Get-Date) - Starting Local PNG Decode Check on: ${local_dir} ======"

    try {
        # 1. 确保本地目标文件夹存在
        if (-not (Test-Path $local_dir)) {
            Write-Host "ERROR: Local target folder ${local_dir} is not accessible. Check path."
            Start-Sleep -Seconds $sleep_time
            continue
        }

        # 2. 获取本地目标文件
        # 只获取本地 PNG 文件
        $local_items = Get-ChildItem -Path $local_dir -Filter "*${target_extension}" -ErrorAction SilentlyContinue |
            Where-Object { $_.PSIsContainer -eq $false }

        # 3. 找出新的 PNG 文件
        # 筛选出本地文件中，文件名不在 $processed_files 列表里的项
        $new_png_files = $local_items |
            Where-Object { $_.Name -notin $processed_files }


        # --- PASS 1: 处理新 PNG 文件 ---
        if ($new_png_files.Count -gt 0) {
            Write-Host "--- PASS 1: Processing ${new_png_files.Count} new PNG file(s) for Decode ---"

            foreach ($file in $new_png_files) {
                $file_name = "$($file.Name)"
                $local_path = "$($file.FullName)"

                Write-Host "Running Python PNG Decoder (decoder_tt_v1.py) on file: ${file_name}"

                # ✅ 修正：只传递文件路径一个参数，匹配 Python 脚本的用法
                & python "$decoder_script" "$local_path"

                if ($LASTEXITCODE -ne 0) {
                    Write-Host "⚠️  Python script failed for PNG file: $file_name"
                } else {
                    # 解码成功后，将文件名添加到已处理列表
                    $processed_files.Add($file_name) | Out-Null
                    Write-Host "✅ Successfully processed and added to history: $file_name"
                }
            }
        }

        # 检查是否发现新项
        if ($new_png_files.Count -eq 0) {
            Write-Host "No new items found."
        }
    }
    catch {
        Write-Host "An error occurred during process: $($_.Exception.Message)"
    }

    Write-Host "====== Task complete. Waiting ${sleep_time} seconds for next check ======"
    Start-Sleep -Seconds $sleep_time
}