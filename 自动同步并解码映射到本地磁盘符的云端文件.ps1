# ============================================
# Configuration (最终修正配置 V6.2 - 修复变量引用 & 空格路径)
# ============================================
# Bitvise 映射的驱动器号 (你实际访问的根)
$remote_drive = "I:"

# 远程目标文件夹的路径
$sync_root_path = "I:\root\ComfyUI\output"

# 本地文件夹
$local_dir = "G:\251112"

# Python 解码脚本路径
$decoder_script = Join-Path -Path $PSScriptRoot -ChildPath "decoder.py"
$json_decoder_script = Join-Path -Path $PSScriptRoot -ChildPath "decoder_json.py"

# 同步时间间距
$sleep_time = 10

# ============================================
# Main Logic Loop
# ============================================
while ($true) {
    Write-Host "====== $(Get-Date) - Starting Two-Pass Sync and Process on: ${sync_root_path} ======"

    try {
        # 1. 确保目标文件夹存在
        if (-not (Test-Path $sync_root_path)) {
            Write-Host "ERROR: Remote target folder ${sync_root_path} is not accessible. Check Bitvise client status."
            Start-Sleep -Seconds $sleep_time
            continue
        }

        # 2. 获取远程项目
        $remote_items = Get-ChildItem -Path $sync_root_path -ErrorAction SilentlyContinue
        # 3. 获取本地项目名称
        $local_items = Get-ChildItem -Path $local_dir | Select-Object -ExpandProperty Name

        # 4. 找出新文件夹、TXT、JSON
        $new_folders = $remote_items | Where-Object { $_.PSIsContainer -eq $true -and $_.Name -notin $local_items }
        $new_txt_files = $remote_items | Where-Object { $_.PSIsContainer -eq $false -and $_.Extension -eq ".txt" -and $_.Name -notin $local_items }
        $new_json_files = $remote_items | Where-Object { $_.PSIsContainer -eq $false -and $_.Extension -eq ".json" -and $_.Name -notin $local_items }


        # --- PASS 1: 处理新文件夹 ---
        if ($new_folders.Count -gt 0) {
            Write-Host "--- PASS 1: Processing ${new_folders.Count} new folder(s) for Video Merge ---"

            foreach ($folder in $new_folders) {
                $folder_name = $folder.Name
                $remote_path = $folder.FullName
                $local_path = "${local_dir}\${folder_name}"

                Write-Host "Copying folder: ${folder_name} from ${remote_path}"
                Copy-Item -Path $remote_path -Destination $local_dir -Recurse -Force

                Write-Host "Running Python for VIDEO MERGE: ${folder_name}"
                & python "$decoder_script" folder "$local_path"
                if ($LASTEXITCODE -ne 0) {
                    Write-Host "⚠️  Python script failed for folder: $folder_name"
                }
            }
        }

        # --- PASS 2: 处理新 JSON 文件 ---
        if ($new_json_files.Count -gt 0) {
            Write-Host "--- PASS 2: Processing ${new_json_files.Count} new JSON file(s) for Frame Decode ---"

            foreach ($file in $new_json_files) {
                # ✅ 修正：正确获取文件名和完整路径
                $file_name = "$($file.Name)"
                $remote_path = "$($file.FullName)"
                $local_path = "${local_dir}\${file_name}"

                Write-Host "Copying JSON file: ${file_name} from ${remote_path}"
                Copy-Item -Path $remote_path -Destination $local_dir -Force

                Write-Host "Running Python JSON Decoder on file: ${file_name}"
                & python "$json_decoder_script" json "$local_path"
                if ($LASTEXITCODE -ne 0) {
                    Write-Host "⚠️  Python script failed for JSON file: $file_name"
                }
            }

            Write-Host "Decoder completed processing ${new_json_files.Count} new JSON file(s)."
        }

        # --- PASS 3: 处理新 TXT 文件 ---
        if ($new_txt_files.Count -gt 0) {
            Write-Host "--- PASS 3: Processing ${new_txt_files.Count} new TXT file(s) for Image Decode ---"

            foreach ($file in $new_txt_files) {
                # ✅ 修正：正确获取文件名和完整路径
                $file_name = "$($file.Name)"
                $remote_path = "$($file.FullName)"
                $local_path = "${local_dir}\${file_name}"

                Write-Host "Copying TXT file: ${file_name} from ${remote_path}"
                Copy-Item -Path $remote_path -Destination $local_dir -Force

                Write-Host "Running Python for IMAGE DECODE: ${file_name}"
                & python "$decoder_script" file "$local_path"
                if ($LASTEXITCODE -ne 0) {
                    Write-Host "⚠️  Python script failed for TXT file: $file_name"
                }
            }
        }

        if ($new_folders.Count -eq 0 -and $new_txt_files.Count -eq 0 -and $new_json_files.Count -eq 0) {
            Write-Host "No new items found."
        }
    }
    catch {
        Write-Host "An error occurred during sync: $($_.Exception.Message)"
    }

    Write-Host "====== Task complete. Waiting ${sleep_time} seconds for next check ======"
    Start-Sleep -Seconds $sleep_time
}