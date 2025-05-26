import React, { useEffect, useState } from 'react';
import {
  Box,
  Container,
  Typography,
  styled,
  Card,
  Button,
  CircularProgress,
  Snackbar,
  Alert,
  IconButton,
  Tooltip,
} from '@mui/material';
import { useTranslation } from 'react-i18next';
import { useParams, useNavigate } from 'react-router-dom';
import { ManualMetadata } from '../services/api';
import { washingMachineMappings } from '../data/manualMappings';
import * as apiService from '../services/api';
import { Download as DownloadIcon } from '@mui/icons-material';

const PageContainer = styled(Box)(({ theme }) => ({
  padding: theme.spacing(3),
  marginTop: '24px',
  minHeight: '100vh',
  background: theme.palette.mode === 'dark' 
    ? 'linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 50%, #16213e 100%)'
    : 'linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%)',
  scrollBehavior: 'smooth',
}));

const ManualCard = styled(Card)(({ theme }) => ({
  padding: theme.spacing(3),
  height: '100%',
  display: 'flex',
  flexDirection: 'column',
  borderRadius: '20px',
  transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
  background: theme.palette.mode === 'dark' 
    ? 'linear-gradient(145deg, rgba(255, 255, 255, 0.05) 0%, rgba(255, 255, 255, 0.02) 100%)'
    : 'rgba(255, 255, 255, 0.95)',
  backdropFilter: 'blur(10px)',
  border: `1px solid ${theme.palette.mode === 'dark' 
    ? 'rgba(255, 255, 255, 0.1)' 
    : 'rgba(255, 255, 255, 0.2)'}`,
  boxShadow: theme.palette.mode === 'dark'
    ? '0 8px 32px rgba(0, 0, 0, 0.3)'
    : '0 8px 32px rgba(0, 0, 0, 0.1)',
  overflow: 'hidden',
  position: 'relative',
  '&::before': {
    content: '""',
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    height: '2px',
    background: theme.palette.mode === 'dark'
      ? 'linear-gradient(90deg, #2196F3 30%, #21CBF3 90%)'
      : 'linear-gradient(90deg, #2196F3 30%, #21CBF3 90%)',
    opacity: 0,
    transition: 'opacity 0.3s ease',
  },
  '&:hover': {
    transform: 'translateY(-8px) scale(1.02)',
    boxShadow: theme.palette.mode === 'dark'
      ? '0 20px 40px rgba(33, 150, 243, 0.3)'
      : '0 20px 40px rgba(33, 203, 243, 0.2)',
    '&::before': {
      opacity: 1,
    },
  },
}));

const LoadingContainer = styled(Box)(({ theme }) => ({
  display: 'flex',
  justifyContent: 'center',
  alignItems: 'center',
  minHeight: '50vh',
  background: theme.palette.mode === 'dark' 
    ? 'linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 50%, #16213e 100%)'
    : 'linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%)',
  borderRadius: '20px',
  margin: theme.spacing(2),
  '& .MuiCircularProgress-root': {
    color: theme.palette.mode === 'dark' 
      ? '#21CBF3' 
      : '#2196F3',
  },
}));

// Helper function to determine product type based on model number
const getProductType = (model: string): string => {
  if (model.startsWith('WW')) return 'Front Load Washing Machine';
  if (model.startsWith('WA')) return 'Top Load Washing Machine';
  if (model.startsWith('WF')) {
    if (model.includes('K')) return 'Commercial Washing Machine';
    return 'Smart Washing Machine';
  }
  if (model.startsWith('QN')) return 'QLED TV';
  return 'Appliance';
};

const ManualScreen: React.FC = () => {
  const { t, i18n } = useTranslation();
  const { categoryId } = useParams<{ categoryId: string }>();
  const [manuals, setManuals] = useState<ManualMetadata[]>([]);
  const [cachedManuals, setCachedManuals] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(true);
  const [uploadingManual, setUploadingManual] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const navigate = useNavigate();

  // Load cached manuals from the server
  useEffect(() => {
    const loadCachedManuals = async () => {
      try {
        const files = await apiService.getFiles();
        const cachedSet = new Set<string>();
        files.forEach(file => {
          if (file.brand && file.model) {
            cachedSet.add(`${file.brand}-${file.model}`);
          }
        });
        setCachedManuals(cachedSet);
      } catch (error) {
        console.error('Failed to load cached manuals:', error);
      }
    };

    loadCachedManuals();
  }, []);

  useEffect(() => {
    let mockManuals: ManualMetadata[];
    
    if (categoryId === 'home_appliances') {
      mockManuals = Object.entries(washingMachineMappings).map(([model, mapping]) => ({
        brand: 'Samsung',
        model: model as keyof typeof washingMachineMappings,
        product_type: getProductType(model),
        year: '2023',
        language: mapping.languages[0]
      }));

      mockManuals.sort((a, b) => {
        const modelA = a.model || '';
        const modelB = b.model || '';
        const typeA = a.product_type || '';
        const typeB = b.product_type || '';
        
        if (typeA === typeB) {
          return modelA.localeCompare(modelB);
        }
        return typeA.localeCompare(typeB);
      });
    } else {
      mockManuals = [
        {
          brand: 'Samsung',
          model: 'QN65Q80B',
          product_type: categoryId?.replace(/_/g, ' '),
          year: '2023',
          language: 'en',
        },
        {
          brand: 'Samsung',
          model: 'QN75QN90B',
          product_type: categoryId?.replace(/_/g, ' '),
          year: '2023',
          language: 'en',
        },
        {
          brand: 'Samsung',
          model: 'QN85QN95B',
          product_type: categoryId?.replace(/_/g, ' '),
          year: '2023',
          language: 'en',
        },
      ];
    }

    setTimeout(() => {
      setManuals(mockManuals);
      setLoading(false);
    }, 1000);
  }, [categoryId]);

  const handleManualSelect = async (manual: ManualMetadata) => {
    const model = manual.model as keyof typeof washingMachineMappings;
    const mapping = washingMachineMappings[model];
    
    if (mapping) {
      try {
        // Get the current language or fallback to English
        const currentLanguage = i18n.language;
        const selectedLanguage = mapping.languages.includes(currentLanguage) ? currentLanguage : 'en';
        
        // Check if manual is already cached
        const manualKey = `${manual.brand || 'Samsung'}-${model}`;
        const isCached = cachedManuals.has(manualKey);
        
        if (isCached) {
          // Navigate directly to chat if manual is already cached
          navigate(`/chat/${selectedLanguage}`, {
            state: {
              manual: {
                ...manual,
                pdfPath: mapping.pdfPath,
                language: selectedLanguage,
                cached: true
              },
              categoryId: categoryId
            }
          });
          return;
        }
        
        setUploadingManual(model);
        setError(null);

        // Fetch the PDF file from the public directory
        const pdfResponse = await fetch(mapping.pdfPath);
        if (!pdfResponse.ok) {
          throw new Error(`Failed to fetch manual PDF: ${pdfResponse.status} ${pdfResponse.statusText}`);
        }
        
        // Verify content type
        const contentType = pdfResponse.headers.get('content-type');
        if (!contentType || !contentType.includes('application/pdf')) {
          console.warn(`Expected PDF but got content-type: ${contentType}`);
          // Continue anyway, but log the warning
        }
        
        const pdfBlob = await pdfResponse.blob();
        
        // Verify blob size
        if (pdfBlob.size === 0) {
          throw new Error('PDF file is empty');
        }
        
        // Create File object with proper name
        const fileName = `${model}_${selectedLanguage}.pdf`;
        const file = new File([pdfBlob], fileName, { type: 'application/pdf' });
        
        // Upload the PDF to the server with metadata
        const uploadResponse = await apiService.uploadFile(file, {
          brand: manual.brand || 'Samsung',
          model: model,
          language: selectedLanguage,
          product_type: manual.product_type || getProductType(model),
          year: manual.year || '2023'
        });
        
        // Update cached manuals set
        setCachedManuals(prev => new Set(prev).add(manualKey));
        
        // Navigate to chat interface immediately
        navigate(`/chat/${selectedLanguage}`, {
          state: {
            manual: {
              ...manual,
              pdfPath: mapping.pdfPath,
              language: selectedLanguage,
              file_id: uploadResponse.file_id
            },
            categoryId: categoryId
          }
        });

      } catch (error) {
        console.error('Error uploading manual:', error);
        setError(t('notifications.uploadError'));
      } finally {
        setUploadingManual(null);
      }
    }
  };

  const handleCloseError = () => {
    setError(null);
  };

  // Function to handle PDF download
  const handleDownloadPDF = (manual: ManualMetadata) => {
    const model = manual.model as keyof typeof washingMachineMappings;
    const mapping = washingMachineMappings[model];
    
    if (mapping && mapping.pdfPath) {
      // Use the pdfPath directly from the mapping
      const pdfUrl = mapping.pdfPath;
      
      // Extract filename from the path for download attribute
      const filename = pdfUrl.split('/').pop() || 'manual.pdf';
      
      // Create a temporary link element and trigger download
      const link = document.createElement('a');
      link.href = pdfUrl;
      link.download = filename;
      link.target = '_blank';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    }
  };

  if (loading) {
    return (
      <LoadingContainer>
        <CircularProgress />
      </LoadingContainer>
    );
  }

  return (
    <PageContainer>
              <Container maxWidth="lg">
        <Box sx={{ 
          textAlign: 'center', 
          mb: 4,
          p: 3,
          borderRadius: '20px',
          background: theme => theme.palette.mode === 'dark' 
            ? 'rgba(255, 255, 255, 0.03)'
            : 'rgba(255, 255, 255, 0.7)',
          backdropFilter: 'blur(10px)',
        }}>
          <Typography 
            variant="h3" 
            gutterBottom
            sx={{
              background: theme => theme.palette.mode === 'dark'
                ? 'linear-gradient(45deg, #2196F3 30%, #21CBF3 90%)'
                : 'linear-gradient(45deg, #2196F3 30%, #21CBF3 90%)',
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
              fontWeight: 'bold',
              mb: 2,
            }}
          >
            {t(`categories.${categoryId}`)}
          </Typography>
          <Typography 
            variant="h6" 
            sx={{ 
              color: theme => theme.palette.mode === 'dark' ? '#b0b0b0' : '#666666',
              fontWeight: 300,
            }}
          >
            {t(`categories.${categoryId}_desc`)}
          </Typography>
        </Box>



        <Box 
          sx={{ 
            display: 'grid',
            gridTemplateColumns: {
              xs: '1fr',
              sm: 'repeat(auto-fit, minmax(300px, 1fr))',
              md: 'repeat(auto-fit, minmax(280px, 1fr))',
              lg: 'repeat(auto-fit, minmax(300px, 1fr))'
            },
            gap: { xs: 2, sm: 3, md: 4 },
            mt: 4,
            mb: 4,
            px: { xs: 1, sm: 2 },
          }}
        >
          {manuals.map((manual, index) => {
            const model = manual.model as keyof typeof washingMachineMappings;
            const mapping = washingMachineMappings[model];
            const isUploading = uploadingManual === model;
            const manualKey = `${manual.brand || 'Samsung'}-${model}`;
            const isCached = cachedManuals.has(manualKey);
            
            return (
              <ManualCard key={index}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 1 }}>
                  <Typography variant="h6" gutterBottom>
                    {manual.brand} {manual.model}
                  </Typography>
                </Box>
                <Typography variant="body2" color="textSecondary" paragraph>
                  {manual.product_type}
                </Typography>
                <Typography variant="body2" color="textSecondary">
                  Year: {manual.year}
                </Typography>
                {mapping && (
                  <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
                    Languages: {mapping.languages.join(', ').toUpperCase()}
                  </Typography>
                )}
                <Box sx={{ flexGrow: 1 }} />
                
                {/* Action buttons container */}
                <Box sx={{ display: 'flex', gap: 1, mt: 2 }}>
                  {/* Main Chat Button */}
                  <Button
                    variant="contained"
                    fullWidth
                    sx={{ 
                      borderRadius: '15px',
                      height: '48px',
                      background: !mapping || isUploading 
                        ? theme => theme.palette.mode === 'dark' 
                          ? 'rgba(255, 255, 255, 0.1)' 
                          : 'rgba(0, 0, 0, 0.1)'
                        : 'linear-gradient(45deg, #2196F3 30%, #21CBF3 90%)',
                      color: !mapping || isUploading 
                        ? theme => theme.palette.mode === 'dark' ? '#666' : '#999'
                        : '#ffffff',
                      fontWeight: 'bold',
                      fontSize: '1rem',
                      textTransform: 'none',
                      boxShadow: !mapping || isUploading 
                        ? 'none'
                        : '0 4px 15px rgba(33, 150, 243, 0.4)',
                      transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                      '&:hover': {
                        background: !mapping || isUploading 
                          ? theme => theme.palette.mode === 'dark' 
                            ? 'rgba(255, 255, 255, 0.1)' 
                            : 'rgba(0, 0, 0, 0.1)'
                          : 'linear-gradient(45deg, #1976d2 30%, #1e88e5 90%)',
                        transform: !mapping || isUploading ? 'none' : 'translateY(-2px)',
                        boxShadow: !mapping || isUploading 
                          ? 'none'
                          : '0 8px 25px rgba(33, 150, 243, 0.6)',
                      },
                      '&:disabled': {
                        background: theme => theme.palette.mode === 'dark' 
                          ? 'rgba(255, 255, 255, 0.05)' 
                          : 'rgba(0, 0, 0, 0.05)',
                        color: theme => theme.palette.mode === 'dark' ? '#444' : '#ccc',
                      },
                    }}
                    onClick={() => handleManualSelect(manual)}
                    disabled={!mapping || isUploading}
                  >
                    {isUploading ? (
                      <CircularProgress size={24} sx={{ color: '#21CBF3' }} />
                    ) : isCached ? (
                      'Chat with AI Assistant'
                    ) : mapping ? (
                      'Chat with AI Assistant'
                    ) : (
                      'Manual Not Available'
                    )}
                  </Button>
                  
                  {/* Download PDF Button */}
                  {mapping && mapping.pdfPath && (
                    <Tooltip title="Download PDF Manual">
                      <IconButton
                        sx={{
                          width: '48px',
                          height: '48px',
                          borderRadius: '15px',
                          background: 'linear-gradient(45deg, #9C27B0 30%, #BA68C8 90%)',
                          color: '#ffffff',
                          boxShadow: '0 4px 15px rgba(156, 39, 176, 0.4)',
                          transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
                          '&:hover': {
                            background: 'linear-gradient(45deg, #7B1FA2 30%, #9C27B0 90%)',
                            transform: 'translateY(-2px)',
                            boxShadow: '0 8px 25px rgba(156, 39, 176, 0.6)',
                          },
                        }}
                        onClick={() => handleDownloadPDF(manual)}
                      >
                        <DownloadIcon />
                      </IconButton>
                    </Tooltip>
                  )}
                </Box>
              </ManualCard>
            );
          })}
        </Box>
      </Container>
      
      <Snackbar 
        open={!!error} 
        autoHideDuration={6000} 
        onClose={handleCloseError}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert 
          onClose={handleCloseError} 
          severity="error" 
          sx={{ 
            width: '100%',
            borderRadius: '15px',
            backdropFilter: 'blur(10px)',
            background: theme => theme.palette.mode === 'dark' 
              ? 'rgba(244, 67, 54, 0.15)' 
              : 'rgba(244, 67, 54, 0.1)',
            border: '1px solid rgba(244, 67, 54, 0.3)',
            color: theme => theme.palette.mode === 'dark' ? '#ff6b6b' : '#d32f2f',
            '& .MuiAlert-icon': {
              color: theme => theme.palette.mode === 'dark' ? '#ff6b6b' : '#d32f2f',
            },
          }}
        >
          {error}
        </Alert>
      </Snackbar>
    </PageContainer>
  );
};

export default ManualScreen; 