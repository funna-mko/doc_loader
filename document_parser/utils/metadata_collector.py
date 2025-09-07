"""Metadata collection utilities for document processing."""

import time
import platform
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass, field

from .file_utils import get_file_info
from .exceptions import DocumentParserError
from ..models.analysis import ProcessingMetadata, DocumentInfo


@dataclass
class ProcessingStage:
    """Information about a processing stage."""
    name: str
    start_time: float
    end_time: Optional[float] = None
    methods_used: List[str] = field(default_factory=list)
    ai_models_used: List[str] = field(default_factory=list)
    success: bool = True
    error_message: Optional[str] = None
    
    @property
    def duration(self) -> Optional[float]:
        """Get the duration of this stage in seconds."""
        if self.end_time is not None:
            return self.end_time - self.start_time
        return None


@dataclass
class TraceabilityInfo:
    """Traceability information for processing operations."""
    operation_id: str
    timestamp: datetime
    input_file: str
    processing_version: str
    system_info: Dict[str, str]
    stages: List[ProcessingStage] = field(default_factory=list)
    total_processing_time: Optional[float] = None


class MetadataCollector:
    """Collects and manages metadata during document processing."""
    
    def __init__(self, processing_version: str = "1.0.0"):
        """
        Initialize metadata collector.
        
        Args:
            processing_version: Version of the processing system
        """
        self.processing_version = processing_version
        self.start_time = time.time()
        self.stages: List[ProcessingStage] = []
        self.current_stage: Optional[ProcessingStage] = None
        self.methods_used: List[str] = []
        self.ai_models_used: List[str] = []
        self.operation_id = self._generate_operation_id()
        
    def _generate_operation_id(self) -> str:
        """Generate a unique operation ID."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"doc_parse_{timestamp}_{id(self)}"
    
    def collect_file_metadata(self, file_path: str) -> DocumentInfo:
        """
        Collect basic file metadata.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            DocumentInfo object with file metadata
            
        Raises:
            DocumentParserError: If file information cannot be collected
        """
        try:
            file_info = get_file_info(file_path)
            
            # Determine format based on extension
            extension = file_info['extension']
            format_mapping = {
                '.xlsx': 'excel',
                '.xls': 'excel',
                '.docx': 'word',
                '.doc': 'word',
                '.pdf': 'pdf'
            }
            
            document_format = format_mapping.get(extension, 'unknown')
            
            return DocumentInfo(
                file_name=file_info['name'],
                format=document_format,
                size=file_info['size'],
                processed_at=datetime.now(),
                processing_version=self.processing_version
            )
            
        except Exception as e:
            raise DocumentParserError(f"Failed to collect file metadata: {e}")
    
    def start_stage(self, stage_name: str) -> None:
        """
        Start a new processing stage.
        
        Args:
            stage_name: Name of the processing stage
        """
        # End current stage if exists
        if self.current_stage is not None:
            self.end_current_stage()
        
        self.current_stage = ProcessingStage(
            name=stage_name,
            start_time=time.time()
        )
    
    def end_current_stage(self, success: bool = True, error_message: Optional[str] = None) -> None:
        """
        End the current processing stage.
        
        Args:
            success: Whether the stage completed successfully
            error_message: Error message if stage failed
        """
        if self.current_stage is not None:
            self.current_stage.end_time = time.time()
            self.current_stage.success = success
            self.current_stage.error_message = error_message
            self.stages.append(self.current_stage)
            self.current_stage = None
    
    def record_method_used(self, method_name: str) -> None:
        """
        Record a processing method that was used.
        
        Args:
            method_name: Name of the method/technique used
        """
        if method_name not in self.methods_used:
            self.methods_used.append(method_name)
        
        # Also add to current stage if active
        if self.current_stage is not None:
            if method_name not in self.current_stage.methods_used:
                self.current_stage.methods_used.append(method_name)
    
    def record_ai_model_used(self, model_name: str) -> None:
        """
        Record an AI model that was used.
        
        Args:
            model_name: Name of the AI model used
        """
        if model_name not in self.ai_models_used:
            self.ai_models_used.append(model_name)
        
        # Also add to current stage if active
        if self.current_stage is not None:
            if model_name not in self.current_stage.ai_models_used:
                self.current_stage.ai_models_used.append(model_name)
    
    def get_processing_metadata(self) -> ProcessingMetadata:
        """
        Get complete processing metadata.
        
        Returns:
            ProcessingMetadata object with all collected information
        """
        # End current stage if still active
        if self.current_stage is not None:
            self.end_current_stage()
        
        total_time = time.time() - self.start_time
        stage_names = [stage.name for stage in self.stages]
        
        return ProcessingMetadata(
            processing_time=total_time,
            methods_used=self.methods_used.copy(),
            ai_models_used=self.ai_models_used.copy(),
            processing_stages=stage_names,
            timestamp=datetime.now(),
            version=self.processing_version
        )
    
    def get_traceability_info(self, input_file: str) -> TraceabilityInfo:
        """
        Get complete traceability information.
        
        Args:
            input_file: Path to the input file
            
        Returns:
            TraceabilityInfo object with complete traceability data
        """
        # End current stage if still active
        if self.current_stage is not None:
            self.end_current_stage()
        
        total_time = time.time() - self.start_time
        
        system_info = {
            'platform': platform.platform(),
            'python_version': platform.python_version(),
            'processor': platform.processor(),
            'hostname': platform.node()
        }
        
        return TraceabilityInfo(
            operation_id=self.operation_id,
            timestamp=datetime.now(),
            input_file=str(Path(input_file).absolute()),
            processing_version=self.processing_version,
            system_info=system_info,
            stages=self.stages.copy(),
            total_processing_time=total_time
        )
    
    def get_stage_summary(self) -> Dict[str, Any]:
        """
        Get a summary of all processing stages.
        
        Returns:
            Dictionary with stage summary information
        """
        summary = {
            'total_stages': len(self.stages),
            'successful_stages': sum(1 for stage in self.stages if stage.success),
            'failed_stages': sum(1 for stage in self.stages if not stage.success),
            'total_duration': sum(stage.duration or 0 for stage in self.stages),
            'stages': []
        }
        
        for stage in self.stages:
            stage_info = {
                'name': stage.name,
                'duration': stage.duration,
                'success': stage.success,
                'methods_count': len(stage.methods_used),
                'ai_models_count': len(stage.ai_models_used)
            }
            if not stage.success and stage.error_message:
                stage_info['error'] = stage.error_message
            
            summary['stages'].append(stage_info)
        
        return summary
    
    def export_traceability_log(self, output_path: str, input_file: str) -> None:
        """
        Export complete traceability information to a JSON file.
        
        Args:
            output_path: Path where to save the traceability log
            input_file: Path to the input file that was processed
        """
        import json
        from datetime import datetime
        
        traceability = self.get_traceability_info(input_file)
        
        # Convert to JSON-serializable format
        log_data = {
            'operation_id': traceability.operation_id,
            'timestamp': traceability.timestamp.isoformat(),
            'input_file': traceability.input_file,
            'processing_version': traceability.processing_version,
            'system_info': traceability.system_info,
            'total_processing_time': traceability.total_processing_time,
            'stages': []
        }
        
        for stage in traceability.stages:
            stage_data = {
                'name': stage.name,
                'start_time': datetime.fromtimestamp(stage.start_time).isoformat(),
                'end_time': datetime.fromtimestamp(stage.end_time).isoformat() if stage.end_time else None,
                'duration': stage.duration,
                'methods_used': stage.methods_used,
                'ai_models_used': stage.ai_models_used,
                'success': stage.success,
                'error_message': stage.error_message
            }
            log_data['stages'].append(stage_data)
        
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(log_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            raise DocumentParserError(f"Failed to export traceability log: {e}")


def create_metadata_collector(processing_version: str = "1.0.0") -> MetadataCollector:
    """
    Create a new metadata collector instance.
    
    Args:
        processing_version: Version of the processing system
        
    Returns:
        MetadataCollector instance
    """
    return MetadataCollector(processing_version)