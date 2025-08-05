import streamlit as st
import requests
import json
import base64
from PIL import Image
import io
import os

# Configure the page
st.set_page_config(
    page_title="Smart RAG API",
    page_icon="🤖",
    layout="wide"
)

# API configuration
API_BASE_URL = "http://localhost:8000"

def main():
    st.title("🤖 Smart RAG API - Document Q&A System")
    st.markdown("Upload documents and ask questions to get intelligent answers!")
    
    # Sidebar for navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox(
        "Choose a page",
        ["Upload Documents", "Ask Questions", "Manage Files", "API Status"]
    )
    
    if page == "Upload Documents":
        upload_page()
    elif page == "Ask Questions":
        query_page()
    elif page == "Manage Files":
        manage_files_page()
    elif page == "API Status":
        status_page()

def upload_page():
    st.header("📁 Upload Documents")
    st.markdown("Upload your documents to enable intelligent question answering.")
    
    # File upload
    uploaded_file = st.file_uploader(
        "Choose a file",
        type=['pdf', 'docx', 'txt', 'jpg', 'jpeg', 'png', 'bmp', 'tiff', 'csv', 'db'],
        help="Supported formats: PDF, DOCX, TXT, Images (JPG, PNG, etc.), CSV, SQLite DB"
    )
    
    if uploaded_file is not None:
        st.write(f"**File:** {uploaded_file.name}")
        st.write(f"**Type:** {uploaded_file.type}")
        st.write(f"**Size:** {uploaded_file.size} bytes")
        
        # Preview for images
        if uploaded_file.type and uploaded_file.type.startswith('image'):
            image = Image.open(uploaded_file)
            st.image(image, caption="Uploaded Image", use_container_width=True)
        
        # Upload button
        if st.button("Upload and Process", type="primary"):
            with st.spinner("Processing document..."):
                try:
                    # Prepare file for upload
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                    
                    # Upload to API
                    response = requests.post(f"{API_BASE_URL}/upload", files=files)
                    
                    if response.status_code == 200:
                        result = response.json()
                        st.success("✅ Document uploaded successfully!")
                        
                        # Display results
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("File ID", result["file_id"][:8] + "...")
                        with col2:
                            st.metric("Chunks Processed", result["chunks_processed"])
                        with col3:
                            st.metric("File Type", result["file_type"])
                        
                        st.json(result)
                    else:
                        st.error(f"❌ Error uploading document: {response.text}")
                        
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")

def query_page():
    st.header("❓ Ask Questions")
    st.markdown("Ask questions about your uploaded documents or analyze images.")
    
    # Get uploaded files
    try:
        files_response = requests.get(f"{API_BASE_URL}/files")
        if files_response.status_code == 200:
            files = files_response.json()["files"]
        else:
            files = []
    except:
        files = []
    
    # File selection
    if files:
        st.subheader("📋 Available Documents")
        file_options = ["All Documents"] + [f"{f['filename']} (ID: {f['file_id'][:8]}...)" for f in files]
        selected_file = st.selectbox("Select document to query (optional):", file_options)
        
        # Extract file ID if specific file selected
        file_id = None
        if selected_file != "All Documents":
            for f in files:
                if f['filename'] in selected_file:
                    file_id = f['file_id']
                    break
    else:
        st.warning("⚠️ No documents uploaded yet. Please upload some documents first.")
        return
    
    # Question input
    question = st.text_area(
        "Enter your question:",
        placeholder="e.g., What are the main points in the document?",
        height=100
    )
    
    # Image upload for multimodal queries
    st.subheader("🖼️ Image Analysis (Optional)")
    uploaded_image = st.file_uploader(
        "Upload an image to analyze with your question",
        type=['jpg', 'jpeg', 'png', 'bmp'],
        help="Upload an image to ask questions about it"
    )
    
    if uploaded_image:
        image = Image.open(uploaded_image)
        st.image(image, caption="Uploaded Image", use_container_width=True)
    
    # Query button
    if st.button("Ask Question", type="primary", disabled=not question.strip()):
        if not question.strip():
            st.warning("Please enter a question.")
            return
        
        with st.spinner("Processing your question..."):
            try:
                # Prepare form data
                form_data = {"question": question}
                if file_id:
                    form_data["file_id"] = file_id
                
                # Add image if provided
                if uploaded_image:
                    image_bytes = uploaded_image.getvalue()
                    image_base64 = base64.b64encode(image_bytes).decode('utf-8')
                    form_data["image_base64"] = image_base64
                
                # Send query using form data instead of JSON
                response = requests.post(f"{API_BASE_URL}/query", data=form_data)
                
                if response.status_code == 200:
                    result = response.json()
                    
                    # Display answer
                    st.subheader("💡 Answer")
                    st.write(result["answer"])
                    
                    # Display confidence
                    confidence_color = "green" if result["confidence"] > 0.7 else "orange" if result["confidence"] > 0.4 else "red"
                    st.markdown(f"**Confidence:** :{confidence_color}[{result['confidence']:.2%}]")
                    
                    # Display sources
                    if result["sources"]:
                        st.subheader("📚 Sources")
                        for i, source in enumerate(result["sources"]):
                            with st.expander(f"Source {i+1}: {source['filename']}"):
                                st.write(f"**Page:** {source['page']}")
                                st.write(f"**Chunk:** {source['chunk_index']}")
                                st.write(f"**Similarity:** {source['similarity_score']:.2%}")
                    
                    # Display context
                    if result["context"]:
                        with st.expander("🔍 Context Used"):
                            st.text(result["context"])
                    
                    # Raw response
                    with st.expander("📄 Raw Response"):
                        st.json(result)
                        
                else:
                    st.error(f"❌ Error processing query: {response.text}")
                    
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")

def manage_files_page():
    st.header("🗂️ Manage Files")
    st.markdown("View and manage your uploaded documents.")
    
    try:
        # Get files
        response = requests.get(f"{API_BASE_URL}/files")
        if response.status_code == 200:
            files = response.json()["files"]
            
            if not files:
                st.info("📭 No files uploaded yet.")
                return
            
            # Display files in a table
            st.subheader("📋 Uploaded Files")
            
            for file in files:
                col1, col2, col3, col4, col5 = st.columns([3, 2, 2, 2, 1])
                
                with col1:
                    st.write(f"**{file['filename']}**")
                with col2:
                    st.write(file['file_type'])
                with col3:
                    st.write(f"{file['chunks_processed']} chunks")
                with col4:
                    st.write(f"ID: {file['file_id'][:8]}...")
                with col5:
                    if st.button("🗑️", key=f"delete_{file['file_id']}"):
                        # Delete file
                        delete_response = requests.delete(f"{API_BASE_URL}/files/{file['file_id']}")
                        if delete_response.status_code == 200:
                            st.success("File deleted!")
                            st.rerun()
                        else:
                            st.error("Error deleting file")
            
        else:
            st.error("Error fetching files")
            
    except Exception as e:
        st.error(f"Error: {str(e)}")

def status_page():
    st.header("📊 API Status")
    st.markdown("Check the status of the RAG API system.")
    
    # Test API connection
    try:
        response = requests.get(f"{API_BASE_URL}/")
        if response.status_code == 200:
            st.success("✅ API is running")
            
            # Get vector store stats
            try:
                stats_response = requests.get(f"{API_BASE_URL}/files")
                if stats_response.status_code == 200:
                    files = stats_response.json()["files"]
                    st.metric("Total Files", len(files))
                    
                    if files:
                        total_chunks = sum(f['chunks_processed'] for f in files)
                        st.metric("Total Chunks", total_chunks)
                        
                        # File types breakdown
                        file_types = {}
                        for f in files:
                            file_types[f['file_type']] = file_types.get(f['file_type'], 0) + 1
                        
                        st.subheader("📈 File Types")
                        for file_type, count in file_types.items():
                            st.write(f"**{file_type}:** {count} files")
                else:
                    st.warning("⚠️ Could not fetch file statistics")
                    
            except Exception as e:
                st.warning(f"⚠️ Could not fetch detailed stats: {str(e)}")
        else:
            st.error("❌ API is not responding")
            
    except Exception as e:
        st.error(f"❌ Cannot connect to API: {str(e)}")
        st.info("Make sure the API server is running on http://localhost:8000")

if __name__ == "__main__":
    main() 