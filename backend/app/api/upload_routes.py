"""
Upload and file management API routes
"""
from flask import Blueprint, request, jsonify, current_app, send_file
from urllib.parse import unquote
import os
import pandas as pd
from werkzeug.utils import secure_filename
from app.core.data_processing import load_data_file, merge_dataframes, analyze_uploaded_file

upload_bp = Blueprint('upload', __name__)

@upload_bp.route('/api/upload', methods=['POST'])
def upload_files():
    """Handle multiple file uploads and merge them"""
    try:
        print("[UPLOAD] === Upload request received ===")
        print(f"[UPLOAD] Content-Type: {request.content_type}")
        print(f"[UPLOAD] Content-Length: {request.content_length}")
        print(f"[UPLOAD] Files in request: {list(request.files.keys())}")
        
        if 'files' not in request.files:
            print("[UPLOAD ERROR] 'files' key not found in request.files")
            print(f"[UPLOAD ERROR] Available keys: {list(request.files.keys())}")
            return jsonify({'error': 'No files provided. Make sure you are sending files with the key "files".'}), 400
        
        files = request.files.getlist('files')
        print(f"[UPLOAD] Number of files: {len(files)}")
        
        if not files or all(file.filename == '' for file in files):
            print("[UPLOAD ERROR] No files selected or all filenames are empty")
            return jsonify({'error': 'No files selected'}), 400
        
        # Validate file count
        if len(files) > 10:
            return jsonify({'error': 'Maximum 10 files allowed'}), 400
        
        if len(files) < 1:
            return jsonify({'error': 'Minimum 1 file required'}), 400
        
        uploaded_files = []
        dataframes = []
        load_errors = []
        
        # Process each file
        for file in files:
            if file and file.filename:
                original_name = file.filename
                filename = secure_filename(file.filename)
                print(f"[UPLOAD] Processing: '{original_name}' -> '{filename}'")
                
                # Handle case where secure_filename strips everything
                if not filename or filename == '':
                    filename = f"upload_{int(pd.Timestamp.now().timestamp())}.csv"
                    print(f"[UPLOAD] Filename was empty after sanitization, using: {filename}")
                
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                print(f"[UPLOAD] Saving to: {filepath}")
                
                # Ensure upload dir exists
                os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
                
                file.save(filepath)
                file_size = os.path.getsize(filepath)
                print(f"[UPLOAD] File saved. Size: {file_size / (1024*1024):.2f} MB")
                
                # Load the data with multiple fallback strategies
                df = None
                ext = os.path.splitext(filename)[1].lower()
                
                # Strategy 1: Try based on extension
                if ext == '.csv':
                    for encoding in ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']:
                        try:
                            df = pd.read_csv(filepath, encoding=encoding, on_bad_lines='skip', low_memory=False)
                            print(f"[UPLOAD] CSV loaded with {encoding}: {df.shape}")
                            break
                        except Exception as e:
                            print(f"[UPLOAD] CSV failed with {encoding}: {e}")
                            continue
                    
                    # If CSV fails, try as Excel (file might be misnamed)
                    if df is None:
                        try:
                            df = pd.read_excel(filepath)
                            print(f"[UPLOAD] Loaded as Excel (was .csv): {df.shape}")
                        except:
                            pass
                            
                elif ext in ['.xlsx', '.xls']:
                    try:
                        df = pd.read_excel(filepath)
                        print(f"[UPLOAD] Excel loaded: {df.shape}")
                    except Exception as e:
                        print(f"[UPLOAD] Excel failed: {e}")
                        # Try as CSV
                        try:
                            df = pd.read_csv(filepath, on_bad_lines='skip', low_memory=False)
                            print(f"[UPLOAD] Loaded as CSV (was Excel ext): {df.shape}")
                        except:
                            pass
                            
                elif ext == '.json':
                    try:
                        df = pd.read_json(filepath)
                        print(f"[UPLOAD] JSON loaded: {df.shape}")
                    except Exception as e:
                        print(f"[UPLOAD] JSON failed: {e}")
                else:
                    # Try CSV as default
                    try:
                        df = pd.read_csv(filepath, on_bad_lines='skip', low_memory=False)
                        print(f"[UPLOAD] Unknown ext, loaded as CSV: {df.shape}")
                    except:
                        pass
                
                if df is not None and len(df) > 0:
                    dataframes.append(df)
                    uploaded_files.append({
                        'filename': filename,
                        'rows': len(df),
                        'columns': len(df.columns)
                    })
                    print(f"[UPLOAD SUCCESS] {filename}: {len(df)} rows, {len(df.columns)} cols")
                else:
                    error_msg = f"Could not load '{original_name}' - file may be corrupt or in an unsupported format"
                    load_errors.append(error_msg)
                    print(f"[UPLOAD ERROR] {error_msg}")
        
        if not dataframes:
            error_detail = 'No valid data files found.'
            if load_errors:
                error_detail += ' Errors: ' + '; '.join(load_errors)
            print(f"[UPLOAD ERROR] {error_detail}")
            return jsonify({'error': error_detail}), 400
        
        # Merge all dataframes
        merged_data = merge_dataframes(dataframes)
        
        # Save merged data
        merged_filename = f"merged_data_{int(pd.Timestamp.now().timestamp())}.csv"
        merged_filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], merged_filename)
        
        # Ensure the upload folder exists
        os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
        
        print(f"[UPLOAD] Saving merged data to: {merged_filepath}")
        print(f"[UPLOAD] Merged shape: {merged_data.shape}")
        
        # Use utf-8-sig for better Windows compatibility
        try:
            merged_data.to_csv(merged_filepath, index=False, encoding='utf-8-sig', lineterminator='\n')
            print("[UPLOAD SUCCESS] Merged data saved successfully")
        except Exception as csv_error:
            print(f"[UPLOAD ERROR] Failed to save CSV: {csv_error}")
            raise
        
        # Get simple preview data (first 50 rows) - just convert to basic format
        preview_data = []
        for i in range(min(50, len(merged_data))):
            row = {}
            for col in merged_data.columns:
                value = merged_data.iloc[i][col]
                if pd.isna(value):
                    row[col] = None
                else:
                    row[col] = str(value)
            preview_data.append(row)
        
        print(f"[UPLOAD SUCCESS] Upload complete! {len(uploaded_files)} files, {len(merged_data)} total rows")
        
        return jsonify({
            'success': True,
            'uploaded_files': uploaded_files,
            'merged_file': {
                'filename': merged_filename,
                'filepath': merged_filepath,
                'total_rows': len(merged_data),
                'total_columns': len(merged_data.columns),
                'column_names': merged_data.columns.tolist()
            },
            'preview_data': preview_data
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[UPLOAD CRITICAL ERROR] {str(e)}")
        return jsonify({'error': str(e)}), 500


@upload_bp.route('/api/preview/<filename>', methods=['GET'])
def get_preview(filename):
    """Get preview of merged data"""
    try:
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        # Load data
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Get preview data (first 50 rows)
        preview_data = []
        for i in range(min(50, len(df))):
            row = {}
            for col in df.columns:
                value = df.iloc[i][col]
                if pd.isna(value):
                    row[col] = None
                else:
                    row[col] = str(value)
            preview_data.append(row)
        
        return jsonify({
            'success': True,
            'preview_data': preview_data,
            'total_rows': len(df),
            'columns': df.columns.tolist()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@upload_bp.route('/api/data/<filename>', methods=['GET'])
def get_data(filename):
    """Get data from uploaded file"""
    try:
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        # Load data
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Handle pagination / limits so the browser doesn't crash on 500k+ row datasets
        limit = request.args.get('limit', default=1000, type=int)
        
        # Convert to JSON - limit rows to prevent massive payload overloads
        df_clean = df.fillna('N/A')
        data = df_clean.head(limit).to_dict('records')
        
        return jsonify({
            'success': True,
            'data': data,
            'columns': df.columns.tolist(),
            'shape': df.shape
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@upload_bp.route('/api/download/<path:filename>', methods=['GET'])
def download_file(filename):
    """Download a file from the uploads folder"""
    try:
        # URL decode the filename in case it contains encoded characters
        filename = unquote(filename)
        
        # Remove any path traversal attempts
        filename = os.path.basename(filename)
        
        # Build the full file path
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        
        # Additional security: ensure the file is within the uploads directory
        filepath = os.path.normpath(os.path.abspath(filepath))
        uploads_dir = os.path.normpath(os.path.abspath(current_app.config['UPLOAD_FOLDER']))
        
        if not filepath.startswith(uploads_dir):
            return jsonify({'error': 'Invalid file path - security violation'}), 400
        
        if not os.path.exists(filepath):
            return jsonify({'error': f'File not found: {filename}'}), 404
        
        if not os.path.isfile(filepath):
            return jsonify({'error': f'Not a file: {filename}'}), 400
        
        # Determine the mimetype based on file extension
        if filename.endswith('.csv'):
            mimetype = 'text/csv'
        elif filename.endswith('.xlsx'):
            mimetype = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        elif filename.endswith('.xls'):
            mimetype = 'application/vnd.ms-excel'
        else:
            mimetype = 'application/octet-stream'
        
        # Use the filename as-is for download
        download_filename = filename
        
        # Try to use download_name (Flask 2.0+), fallback to attachment_filename (older Flask)
        try:
            return send_file(
                filepath,
                mimetype=mimetype,
                as_attachment=True,
                download_name=download_filename
            )
        except TypeError:
            # Fallback for older Flask versions (Flask < 2.0)
            try:
                return send_file(
                    filepath,
                    mimetype=mimetype,
                    as_attachment=True,
                    attachment_filename=download_filename
                )
            except Exception:
                # Last resort: send without specifying download name
                return send_file(
                    filepath,
                    mimetype=mimetype,
                    as_attachment=True
                )
        
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        file_name = filename if 'filename' in locals() else 'unknown'
        print(f"Download error for file '{file_name}': {error_details}")
        return jsonify({
            'error': str(e),
            'message': f'Failed to download file: {file_name}'
        }), 500
